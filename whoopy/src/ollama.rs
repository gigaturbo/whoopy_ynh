//! The AI machine as Whoopy sees it: the check that it is ready, its model
//! list (llama.cpp's `/v1/models`), and its Wake-on-LAN packet.

use std::{
    io,
    net::{Ipv4Addr, SocketAddr},
    time::Duration,
};

use serde::{Deserialize, Serialize};

use crate::wake::{Machine, parse_mac, send_magic_packet};

const PROBE_TIMEOUT: Duration = Duration::from_millis(1500);
const LIST_TIMEOUT: Duration = Duration::from_secs(5);
/// Model lists are cut to this many names before they reach a model.
const MAX_MODELS: usize = 200;

pub struct Ollama {
    /// Ollama's own address, or a proxy's prefix in front of it: Ollama's
    /// paths are appended. No trailing slash; empty when there is no Ollama.
    url: String,
    /// llama.cpp's address, or a proxy's prefix in front of it: `/v1/models`
    /// is appended. No trailing slash; empty when there is none.
    llamacpp: String,
    /// Sent as a Bearer token to those two addresses, for a proxy that asks
    /// for one.
    key: Option<String>,
    http: reqwest::Client,
}

/// How far the AI machine is from answering.
#[derive(Clone, Copy, Debug, PartialEq, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum Reach {
    /// The check address answers.
    Up,
    /// The machine's network answers (a connection, or a refusal), its
    /// server not yet.
    Starting,
    /// Nothing answers: asleep, off or out of reach.
    Down,
    /// Nothing to check: no saved address and no Ollama.
    Unset,
}

/// llama.cpp's model list. In router mode each model says whether it is
/// loaded; a single server says nothing, so none counts as loaded.
#[derive(Deserialize)]
struct ModelList {
    data: Vec<Model>,
}

#[derive(Deserialize)]
struct Model {
    id: String,
    #[serde(default)]
    status: Option<Status>,
}

#[derive(Deserialize)]
struct Status {
    value: String,
}

impl Ollama {
    pub fn new(url: &str, llamacpp: &str, key: Option<String>) -> Self {
        let http = reqwest::Client::builder()
            .redirect(reqwest::redirect::Policy::none())
            .build()
            .expect("an HTTP client with no TLS always builds");
        Self {
            url: url.trim_end_matches('/').into(),
            llamacpp: llamacpp.trim_end_matches('/').into(),
            key,
            http,
        }
    }

    fn get(&self, path: &str, timeout: Duration) -> reqwest::RequestBuilder {
        let req = self
            .http
            .get(format!("{}{path}", self.url))
            .timeout(timeout);
        match &self.key {
            Some(key) => req.bearer_auth(key),
            None => req,
        }
    }

    /// The address checked: the saved one, else Ollama's `/api/version`,
    /// else none.
    pub fn check_address(&self, check: &str) -> Option<String> {
        match (check, self.url.as_str()) {
            ("", "") => None,
            ("", url) => Some(format!("{url}/api/version")),
            (c, _) => Some(c.to_owned()),
        }
    }

    /// Up, or else whether the machine's network answers on the check port.
    pub async fn reach(&self, check: &str) -> Reach {
        let Some(address) = self.check_address(check) else {
            return Reach::Unset;
        };
        if self.up(check).await {
            return Reach::Up;
        }
        let Some(addr) = reqwest::Url::parse(&address).ok().and_then(|u| {
            Some((
                u.host_str()?.trim_matches(['[', ']']).to_owned(),
                u.port_or_known_default()?,
            ))
        }) else {
            return Reach::Down;
        };
        match tokio::time::timeout(PROBE_TIMEOUT, tokio::net::TcpStream::connect(addr)).await {
            Ok(Ok(_)) => Reach::Starting,
            Ok(Err(e)) if e.kind() == io::ErrorKind::ConnectionRefused => Reach::Starting,
            _ => Reach::Down,
        }
    }

    /// llama.cpp's models, or None when it is not set or does not answer.
    pub async fn installed(&self) -> Option<Vec<String>> {
        self.list(|_| true).await
    }

    /// The models llama.cpp has in memory, or None as for `installed`.
    pub async fn loaded(&self) -> Option<Vec<String>> {
        self.list(|m| m.status.as_ref().is_some_and(|s| s.value == "loaded"))
            .await
    }

    /// False when no llama.cpp address is set.
    pub fn has_models(&self) -> bool {
        !self.llamacpp.is_empty()
    }

    async fn list(&self, keep: impl Fn(&Model) -> bool) -> Option<Vec<String>> {
        if !self.has_models() {
            return None;
        }
        let mut req = self
            .http
            .get(format!("{}/v1/models", self.llamacpp))
            .timeout(LIST_TIMEOUT);
        if let Some(key) = &self.key {
            req = req.bearer_auth(key);
        }
        let list: ModelList = req
            .send()
            .await
            .ok()?
            .error_for_status()
            .ok()?
            .json()
            .await
            .ok()?;
        Some(
            list.data
                .into_iter()
                .filter(|m| keep(m))
                .take(MAX_MODELS)
                .map(|m| m.id)
                .collect(),
        )
    }
}

impl Machine for Ollama {
    // /api/version and /v1/models load no model, so they do not keep the
    // machine awake. A saved address is up on any answer below 500: a
    // proxy's 401 means it runs, a server still loading answers 503. The
    // key goes only to the Ollama or llama.cpp address's host and port.
    async fn up(&self, check: &str) -> bool {
        if !self.can_check(check) {
            return false;
        }
        if check.is_empty() {
            let resp = self.get("/api/version", PROBE_TIMEOUT).send().await;
            return resp.is_ok_and(|r| r.status().is_success());
        }
        let mut req = self.http.get(check).timeout(PROBE_TIMEOUT);
        if let Some(key) = &self.key
            && (same_origin(check, &self.url) || same_origin(check, &self.llamacpp))
        {
            req = req.bearer_auth(key);
        }
        req.send().await.is_ok_and(|r| r.status().as_u16() < 500)
    }

    fn can_check(&self, check: &str) -> bool {
        self.check_address(check).is_some()
    }

    fn send_packet(&self, mac: &str, broadcast: Ipv4Addr) -> io::Result<()> {
        if mac.is_empty() {
            return Err(io::Error::other("no MAC address is saved"));
        }
        let mac = parse_mac(mac)
            .ok_or_else(|| io::Error::other(format!("not a MAC address: {mac:?}")))?;
        send_magic_packet(mac, SocketAddr::new(broadcast.into(), 9))
    }
}

/// Same scheme, host and port.
fn same_origin(a: &str, b: &str) -> bool {
    match (reqwest::Url::parse(a), reqwest::Url::parse(b)) {
        (Ok(a), Ok(b)) => a.origin() == b.origin(),
        _ => false,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use tokio::{
        io::{AsyncReadExt, AsyncWriteExt},
        net::TcpListener,
    };

    /// Answers one request with a model list, and returns that request's head.
    async fn stub() -> (String, tokio::task::JoinHandle<String>) {
        stub_status("200 OK").await
    }

    async fn stub_status(status: &'static str) -> (String, tokio::task::JoinHandle<String>) {
        let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
        let url = format!("http://{}", listener.local_addr().unwrap());
        let task = tokio::spawn(async move {
            let (mut conn, _) = listener.accept().await.unwrap();
            let mut buf = vec![0; 4096];
            let n = conn.read(&mut buf).await.unwrap();
            let body = r#"{"data":[{"id":"m1","status":{"value":"loaded"}},{"id":"m2","status":{"value":"unloaded"}},{"id":"m3"}]}"#;
            let reply = format!(
                "HTTP/1.1 {status}\r\ncontent-type: application/json\r\ncontent-length: {}\r\nconnection: close\r\n\r\n{body}",
                body.len()
            );
            conn.write_all(reply.as_bytes()).await.unwrap();
            String::from_utf8_lossy(&buf[..n]).to_lowercase()
        });
        (url, task)
    }

    #[tokio::test]
    async fn keeps_the_prefix_and_sends_the_key() {
        let (url, task) = stub().await;
        let machine = Ollama::new("", &format!("{url}/api/llamacpp/"), Some("k1".into()));
        assert_eq!(
            machine.installed().await,
            Some(vec!["m1".into(), "m2".into(), "m3".into()])
        );
        let head = task.await.unwrap();
        assert!(head.starts_with("get /api/llamacpp/v1/models "), "{head}");
        assert!(head.contains("authorization: bearer k1\r\n"), "{head}");
    }

    #[tokio::test]
    async fn loaded_is_what_the_router_says_is_loaded() {
        let (url, task) = stub().await;
        let machine = Ollama::new("", &url, None);
        assert_eq!(machine.loaded().await, Some(vec!["m1".to_string()]));
        task.await.unwrap();
    }

    #[tokio::test]
    async fn the_key_goes_to_the_llamacpp_host_too() {
        let (url, task) = stub_status("200 OK").await;
        let machine = Ollama::new("", &format!("{url}/api/llamacpp"), Some("k1".into()));
        assert!(machine.up(&format!("{url}/api/llamacpp/v1/models")).await);
        let head = task.await.unwrap();
        assert!(head.contains("authorization: bearer k1\r\n"), "{head}");
    }

    #[tokio::test]
    async fn no_key_no_header() {
        let (url, task) = stub().await;
        assert!(Ollama::new(&url, "", None).up("").await);
        let head = task.await.unwrap();
        assert!(head.starts_with("get /api/version "), "{head}");
        assert!(!head.contains("authorization"), "{head}");
    }

    #[tokio::test]
    async fn a_saved_address_is_up_below_500() {
        let (url, task) = stub_status("401 Unauthorized").await;
        let ollama = Ollama::new("http://192.0.2.1:11434", "", Some("k1".into()));
        assert!(ollama.up(&format!("{url}/v1/models")).await);
        let head = task.await.unwrap();
        assert!(head.starts_with("get /v1/models "), "{head}");
        // Another host than Ollama's: no key.
        assert!(!head.contains("authorization"), "{head}");

        let (url, task) = stub_status("503 Service Unavailable").await;
        let check = format!("{url}/v1/models");
        assert!(!ollama.up(&check).await);
        task.await.unwrap();
    }

    #[tokio::test]
    async fn the_key_goes_to_the_ollama_host_only() {
        let (url, task) = stub_status("200 OK").await;
        let ollama = Ollama::new(&format!("{url}/api/ollama"), "", Some("k1".into()));
        assert!(ollama.up(&format!("{url}/api/speaches/v1/models")).await);
        let head = task.await.unwrap();
        assert!(head.contains("authorization: bearer k1\r\n"), "{head}");
    }

    #[tokio::test]
    async fn unset_without_ollama_or_address() {
        let none = Ollama::new("", "", None);
        assert_eq!(none.check_address(""), None);
        assert_eq!(none.reach("").await, Reach::Unset);
        assert!(!none.up("").await);
        assert_eq!(none.installed().await, None);
        let (url, task) = stub().await;
        assert_eq!(none.reach(&format!("{url}/v1/models")).await, Reach::Up);
        task.await.unwrap();
    }

    #[tokio::test]
    async fn starting_when_the_network_answers() {
        // A server answering 503: the machine is on, its server not ready.
        let (url, task) = stub_status("503 Service Unavailable").await;
        let ollama = Ollama::new("http://192.0.2.1:11434", "", None);
        let check = format!("{url}/v1/models");
        // reach probes, then connects: the stub answers the probe only, and
        // the closed listener refuses the connect, which is starting too.
        assert_eq!(ollama.reach(&check).await, Reach::Starting);
        task.await.unwrap();
        // A port nothing listens on: refused, so the machine is on.
        let free = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
        let port = free.local_addr().unwrap().port();
        drop(free);
        let closed = format!("http://127.0.0.1:{port}/v1/models");
        assert_eq!(ollama.reach(&closed).await, Reach::Starting);
        assert_eq!(ollama.reach("not a url").await, Reach::Down);
    }
}
