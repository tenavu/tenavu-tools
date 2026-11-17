# mule-tools

Unofficial developer tools for MuleSoft. This is a community project and is not affiliated with or endorsed by MuleSoft.

## Secure Properties

A local web tool to encrypt and decrypt values for [MuleSoft Secure Configuration Properties](https://docs.mulesoft.com/mule-runtime/latest/secure-configuration-properties).

- **Local only.** The server listens on `127.0.0.1`. Your key and value never leave your machine.
- **Official engine.** Encryption is done by MuleSoft's own Secure Properties Tool, so the output is exactly what the runtime expects.
- **No copy of the jar in this repository.** The tool is downloaded from MuleSoft's documentation on first run, with your confirmation.

### Requirements

- Python 3
- Java 17 (`java` on your `PATH`, or `JAVA_HOME` pointing to a JDK 17)
- Internet access on the first run only, to download the official jar

### First run

```bash
cd secure-properties
python3 server.py
```

If the MuleSoft jar is not in `vendor/` yet, the server:

1. shows the download source (`https://docs.mulesoft.com/mule-runtime/latest/_attachments/secure-properties-tool-j17.jar`) and the target path;
2. asks `Download it now? [y/N]`. Nothing is downloaded unless you answer `y`;
3. downloads the file to `vendor/secure-properties-tool-j17.jar`;
4. checks its SHA-256 against the value pinned in `server.py`. If it does not match, the file is deleted and the server stops;
5. starts the server at http://127.0.0.1:8765.

The server must be started from a terminal, so the confirmation can be asked. If you run it non-interactively, it stops with instructions.

To download the jar yourself instead, get the file from the URL above and save it as `vendor/secure-properties-tool-j17.jar`. The server then checks it the same way.

Set another port with `MULE_TOOLS_PORT=9000 python3 server.py`.

### Using the tool

Open http://127.0.0.1:8765 and choose the operation, algorithm, mode and key. Encrypted output comes back wrapped as `![value]`, ready to paste into a properties file.

The key must be the same one the runtime receives, for example through `runtime.property`.

### Limits

- The jar does not accept the `#` character in keys or values. The tool refuses them.
- Only the algorithms and modes the official tool supports are offered.

### Tests

```bash
cd secure-properties
python3 -m unittest test_server
```

The tests need the jar in `vendor/`. They cover the documented test vector, an AES round trip, input validation, path traversal, and the download guard (a checksum mismatch keeps nothing, and a non-interactive run never downloads).

### Updating the pinned jar

If MuleSoft publishes a new jar, the checksum in `server.py` (`JAR_SHA256`) will no longer match. Check the new file yourself, then update `JAR_URL` and `JAR_SHA256` in one change.

### License

Apache License 2.0. See `LICENSE` and `NOTICE`.

### Third-party material

- `secure-properties/static/tokens.css` and `secure-properties/static/favicon.svg`: design tokens and brand symbol from the author's design system.
- `secure-properties/static/fonts/`: Source Sans 3, under the SIL Open Font License (`OFL.txt`). Attribution is in `NOTICE`.
- The MuleSoft Secure Properties Tool is downloaded from MuleSoft and is not redistributed here. It is governed by MuleSoft's own terms.
