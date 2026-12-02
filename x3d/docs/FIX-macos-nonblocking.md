# ratty 0.6.0 bug: ratty-mcp set_view / set_shape fail on macOS ("mismatched control request ID")

Status: diagnosed locally on macOS (Darwin 25, arm64, official v0.6.0 binaries). **Not reported upstream.**
Filing it or opening a PR at orhun/ratty needs the user's yes.

## Symptom
Through `ratty-mcp`, `terminal_state` works but `set_view` and `set_shape` fail within about 20 ms:
`ratty-mcp: set_view request failed after 21 ms: Ratty returned a mismatched control request ID`.

## Evidence
1. The exact request ratty-mcp sends (captured with a fake endpoint via `RATTY_MCP_ENDPOINT_FILE`) is valid:
   `{"protocol_version":1,"request_id":1,"token":…,"command":"set_view","parameters":{"slot":null,…,"mode":"perspective","yaw_degrees":35.0,…}}`
2. The same bytes sent **in one write** from Python get `{"result":{"accepted":true}}`.
3. The same request sent **in 8-byte writes** gets a broken pipe / early close.
4. The GUI answers parse failures with `request_id: 0` (`ControlResponse::coded_error("invalid_request", …)` has no `.for_request`),
   which the client reports as "mismatched control request ID". That hides the real error.

## Root cause (inferred from code, consistent with all evidence)
`src/control.rs`: the listener is `set_nonblocking(true)` (line ~361) so the accept loop can poll for shutdown.
On macOS/BSD, sockets returned by `accept()` **inherit O_NONBLOCK**; on Linux they don't.
`handle_connection` sets read and write timeouts but never calls `set_nonblocking(false)`. So when a request arrives in
several TCP segments, `read_until(b'\n')` hits `WouldBlock`, and the request is rejected as `invalid_request`.
`serde_json::to_writer` on an unbuffered `TcpStream` makes many small writes, which is why big commands fail and
`get_state` (short) usually passes. Linux CI would not see this.

## Proposed fix (one line, not built or tested here)
```rust
fn handle_connection(mut stream: TcpStream, tx: &mpsc::Sender<PendingCommand>, token: &str) {
    let _ = stream.set_nonblocking(false); // accepted sockets inherit O_NONBLOCK on macOS/BSD
    let _ = stream.set_read_timeout(Some(RESPONSE_TIMEOUT));
```
Belt and braces on the client side: wrap the stream in a `BufWriter` in `ControlClient::request` so each request is one write.
Optional: echo the request ID on `invalid_request` when the ID can be parsed, so the real error reaches the user.

## Workaround in use
`teapot/ratty_ctl.py` sends each request in a single write.

## Draft issue text (only to post with the user's yes)
> **ratty-mcp set_view/set_shape fail on macOS with "mismatched control request ID"**
> On macOS, accepted sockets inherit O_NONBLOCK from the non-blocking listener in `control.rs`, so multi-segment
> requests fail with `invalid_request` (returned with request_id 0). Reproducible with v0.6.0 aarch64-apple-darwin.
> One-line fix: `stream.set_nonblocking(false)` at the top of `handle_connection`.
