//! The Ollama server: its HTTP API and its Wake-on-LAN packet.

use std::{
    io,
    net::{Ipv4Addr, SocketAddr},
    time::Duration,
};

use serde::Deserialize;

use crate::wake::{Machine, parse_mac, send_magic_packet};

const PROBE_TIMEOUT: Duration = Duration::from_millis(1500);
const LIST_TIMEOUT: Duration = Duration::from_secs(5);
/// Model lists are cut to this many names before they reach a model.
const MAX_MODELS: usize = 200;

pub struct Ollama {
    /// Ollama's own address, or a proxy's prefix in front of it: Ollama's
    /// paths are appended. No trailing slash.
    url: String,
    /// Sent as a Bearer token, for a proxy that asks for one.
    key: Option<String>,
    http: reqwest::Client,
}

#[derive(Deserialize)]
struct ModelList {
    models: Vec<Model>,
}

#[derive(Deserialize)]
struct Model {
    name: String,
}

impl Ollama {
    pub fn new(url: &str, key: Option<String>) -> Self {
        let http = reqwest::Client::builder()
            .redirect(reqwest::redirect::Policy::none())
            .build()
            .expect("an HTTP client with no TLS always builds");
        Self {
            url: url.trim_end_matches('/').into(),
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

    /// Installed models (`/api/tags`), or None when Ollama does not answer.
    pub async fn installed(&self) -> Option<Vec<String>> {
        self.list("/api/tags").await
    }

    /// Models in memory (`/api/ps`), or None when Ollama does not answer.
    pub async fn loaded(&self) -> Option<Vec<String>> {
        self.list("/api/ps").await
    }

    async fn list(&self, path: &str) -> Option<Vec<String>> {
        let resp = self.get(path, LIST_TIMEOUT).send().await;
        let list: ModelList = resp.ok()?.error_for_status().ok()?.json().await.ok()?;
        Some(
            list.models
                .into_iter()
                .take(MAX_MODELS)
                .map(|m| m.name)
                .collect(),
        )
    }
}

impl Machine for Ollama {
    // /api/version loads no model, so it does not keep the machine awake.
    async fn up(&self) -> bool {
        let resp = self.get("/api/version", PROBE_TIMEOUT).send().await;
        resp.is_ok_and(|r| r.status().is_success())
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

#[cfg(test)]
mod tests {
    use super::*;
    use tokio::{
        io::{AsyncReadExt, AsyncWriteExt},
        net::TcpListener,
    };

    /// Answers one request with a model list, and returns that request's head.
    async fn stub() -> (String, tokio::task::JoinHandle<String>) {
        let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
        let url = format!("http://{}", listener.local_addr().unwrap());
        let task = tokio::spawn(async move {
            let (mut conn, _) = listener.accept().await.unwrap();
            let mut buf = vec![0; 4096];
            let n = conn.read(&mut buf).await.unwrap();
            let body = r#"{"models":[{"name":"m:1"}]}"#;
            let reply = format!(
                "HTTP/1.1 200 OK\r\ncontent-type: application/json\r\ncontent-length: {}\r\nconnection: close\r\n\r\n{body}",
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
        let ollama = Ollama::new(&format!("{url}/api/ollama/"), Some("k1".into()));
        assert_eq!(ollama.installed().await, Some(vec!["m:1".to_string()]));
        let head = task.await.unwrap();
        assert!(head.starts_with("get /api/ollama/api/tags "), "{head}");
        assert!(head.contains("authorization: bearer k1\r\n"), "{head}");
    }

    #[tokio::test]
    async fn no_key_no_header() {
        let (url, task) = stub().await;
        assert!(Ollama::new(&url, None).up().await);
        let head = task.await.unwrap();
        assert!(head.starts_with("get /api/version "), "{head}");
        assert!(!head.contains("authorization"), "{head}");
    }
}
