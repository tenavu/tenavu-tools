# tenavu-tools

Unofficial developer tools for MuleSoft, part of the [tenavu](https://github.com/tenavu) family (formerly `mule-tools`). This is a community project and is not affiliated with or endorsed by Salesforce or MuleSoft.

Today it has one tool, **Secure Properties**. More tools may be added to this repository later.

## Contents

- [Secure Properties](#secure-properties): what it does and why it runs locally
- [Requirements](#requirements)
- [Install and run](#install-and-run)
- [First run and the MuleSoft jar](#first-run-and-the-mulesoft-jar)
- [Using the tool](#using-the-tool)
- [Use the output in a Mule application](#use-the-output-in-a-mule-application)
- [Troubleshooting](#troubleshooting)
- [Share it with colleagues](#share-it-with-colleagues)
- [Security notes](#security-notes)
- [Tests](#tests)
- [Project layout](#project-layout)
- [Updating the pinned jar](#updating-the-pinned-jar)
- [License and third-party material](#license-and-third-party-material)

## Secure Properties

A local web tool to encrypt and decrypt values for [MuleSoft Secure Configuration Properties](https://docs.mulesoft.com/mule-runtime/latest/secure-configuration-properties).

- **Runs on your machine.** The server listens only on `127.0.0.1`. The key and the value are sent from your browser to that local server and nowhere else.
- **Uses MuleSoft's own engine.** Encryption and decryption are done by the official MuleSoft Secure Properties Tool, so the output is exactly what the runtime expects.
- **Does not bundle the jar.** The tool is downloaded from MuleSoft's documentation the first time you run it, and only after you confirm.

If you only want to encrypt a value once, jump to [Install and run](#install-and-run).

## Requirements

| What | Why | How to check |
|---|---|---|
| Python 3 (standard library only, no `pip install`) | runs the local server | `python3 --version` |
| Java 17 | runs MuleSoft's tool | `java -version` should say `17` |
| A web browser | the user interface | any |
| Internet, first run only | downloads the MuleSoft jar | — |

Java can come from any JDK 17 distribution (for example Temurin). If you have several JDKs, set `JAVA_HOME` to the JDK 17 folder. The server uses `$JAVA_HOME/bin/java` when it exists, and falls back to `java` on your `PATH` otherwise.

```bash
# Use a specific JDK for this terminal session only
export JAVA_HOME=/path/to/jdk-17
```

## Install and run

1. Get the code:

   ```bash
   git clone https://github.com/tenavu/tenavu-tools.git
   cd tenavu-tools/secure-properties
   ```

   You do not need to download the jar yourself. The server does that on first run.

2. Start the server:

   ```bash
   python3 server.py
   ```

3. Open the tool in your browser:

   **http://127.0.0.1:8765**

4. To stop the server, press `Ctrl+C` in the terminal.

To use another port, set `TENAVU_TOOLS_PORT` before starting (it was `MULE_TOOLS_PORT` before the rename, and the old name is no longer read):

```bash
TENAVU_TOOLS_PORT=9000 python3 server.py
```

Then open http://127.0.0.1:9000.

## First run and the MuleSoft jar

The MuleSoft jar is not in this repository. On the first run, if `vendor/secure-properties-tool-j17.jar` does not exist, the server:

1. prints where the file comes from and where it will be saved:

   ```text
   The MuleSoft Secure Properties Tool is not installed yet.
   Source: https://docs.mulesoft.com/mule-runtime/latest/_attachments/secure-properties-tool-j17.jar
   It is downloaded from MuleSoft's documentation to: .../tenavu-tools/vendor/secure-properties-tool-j17.jar
   Download it now? [y/N]
   ```

2. waits for your answer. **Nothing is downloaded unless you type `y` and press Enter.** Any other answer stops the server.
3. downloads the file (about 1 MB).
4. checks its SHA-256 against the value pinned in `server.py`. If the hash does not match, the file is deleted and the server stops. Nothing is kept.
5. starts the server.

Notes:

- The confirmation needs a terminal. If you start the server from a script or an IDE run button without a terminal, it stops and tells you to run it in a terminal or to download the jar yourself.
- If you prefer to download the jar yourself, get it from the source URL above and save it at `vendor/secure-properties-tool-j17.jar` (inside the `tenavu-tools` folder, next to `secure-properties`). The server checks the hash the same way.
- The jar is ignored by Git (`vendor/` is in `.gitignore`), so it is never committed.

## Using the tool

The page has these fields:

| Field | What to choose | Notes |
|---|---|---|
| Operation | **Encrypt** or **Decrypt** | |
| Algorithm | `AES` (default), `Blowfish`, `DES`, `DESede`, `RC2`, `RCA` | Must match the algorithm in your Mule config |
| Mode | `CBC` (default), `CFB`, `ECB`, `OFB` | Must match the mode in your Mule config |
| Key | The secret key | Must be exactly the key the runtime receives. Hidden on screen. |
| Value | The text to encrypt, or the encrypted value to decrypt | When decrypting, `![...]` is accepted and the wrapper is removed for you |
| Use random IV | Off by default | Turn on only if your Mule config uses random IVs |
| Result | The output | Encrypted output is wrapped as `![value]` |

Click **Run**. Click **Clear** to empty the key, the value and the result.

### Example

The example below is the one published in MuleSoft's documentation. Do not use a documentation key for real secrets.

| Operation | Algorithm | Mode | Key | Value | Result |
|---|---|---|---|---|---|
| Encrypt | Blowfish | CBC | `mulesoft` | `some value to encrypt` | `![8q5e1+jy0cND2iV2WPThahmz6XsDwB6Z]` |

To check a round trip, paste the result into Value, switch Operation to **Decrypt** and use the same key, algorithm and mode. You should get the original text back.

### Keys and characters

- Keys and values must not contain the `#` character. The official jar does not accept it, and the tool refuses it with a message.
- Keep the key somewhere safe. Without it, encrypted values cannot be decrypted.

### Command line (optional)

The web page is the normal way to use the tool. The same engine is available from the terminal through the jar, after the first run:

```bash
java -cp vendor/secure-properties-tool-j17.jar com.mulesoft.tools.SecurePropertiesTool \
  string encrypt Blowfish CBC mulesoft "some value to encrypt"
```

Run it from the `tenavu-tools` folder. Do not add secrets to shell history if you can avoid it.

## Use the output in a Mule application

The output is designed to be pasted into a properties file or a YAML file that the Secure Configuration Properties module reads.

**Properties file** (`config.properties`):

```properties
db.password=![8q5e1+jy0cND2iV2WPThahmz6XsDwB6Z]
```

**YAML file** (`config.yaml`). Quote the value so YAML reads it as text:

```yaml
db:
  password: "![8q5e1+jy0cND2iV2WPThahmz6XsDwB6Z]"
```

In your Mule application:

- Declare the secure configuration in your Mule XML, pointing `file` to the encrypted file and `key` to the runtime property that carries the key. MuleSoft's documentation shows the form `key="${runtime.property}"`. Check the current docs for the exact attribute names and for any `algorithm` and `mode` attributes, and make them match the tool's choices.
- Read encrypted values with the `secure::` prefix, for example `${secure::db.password}`.
- Give the runtime the key through the property named in `key` (`runtime.property` in the example above). Do not put the key in the properties file.

## Troubleshooting

| What you see | What it means | What to do |
|---|---|---|
| `Java was not found` | No `java` on the `PATH`, and no valid `JAVA_HOME` | Install JDK 17 and set `JAVA_HOME` (see [Requirements](#requirements)) |
| `The jar at ... does not match the expected SHA-256` | The jar on disk is not the one this version expects | Delete `vendor/secure-properties-tool-j17.jar` and run `server.py` again |
| `Checksum mismatch` during download | The downloaded file is not the expected jar | Nothing was kept. Try again later. If it repeats, the pinned hash may need an update (see [Updating the pinned jar](#updating-the-pinned-jar)) |
| `Download declined. The server did not start.` | You did not type `y` | Run the server again and confirm, or download the jar yourself |
| `Run server.py in a terminal to confirm the download` | The server was started without a terminal | Start it from a terminal |
| `The local server is not reachable` (in the page) | The server is not running, or you are on another port | Start `server.py` and check the port |
| `The MuleSoft jar could not process the input` | Wrong key, algorithm or mode for this value. For decryption, this is the usual cause. | Check the three fields |
| `The MuleSoft jar does not accept the # character` | `#` in the key or value | Use a key or value without `#` |
| Port already in use | Another program uses 8765 | Use `TENAVU_TOOLS_PORT` |

## Share it with colleagues

Send them this repository's URL and tell them to follow [Install and run](#install-and-run). Each person runs the tool on their own machine, and each one downloads the jar from MuleSoft's documentation.

Do not host the tool on a shared server or cloud service. The point of this tool is that the key and the value never leave the machine that uses it. A hosted copy would receive the secrets in transit and in its logs, which is the risk the tool exists to avoid.

## Security notes

- The server binds to `127.0.0.1` only. Other computers on your network cannot reach it.
- The key and the value are passed to the jar as command arguments, never through a shell, and are not logged. The server's log shows only the request path and status.
- Error messages never repeat the key or the value.
- The browser page sets a Content Security Policy that blocks scripts and styles from other sites.
- The jar is verified by SHA-256 before it runs. Keep the pinned hash in `server.py` up to date only after checking a new jar yourself.
- Clear the key field when you are done, or close the browser tab.

## Tests

```bash
cd secure-properties
python3 -m unittest test_server
```

The tests need the jar in `vendor/`. They cover:

- the documented test vector (encrypt with Blowfish, CBC, key `mulesoft`);
- an AES round trip;
- input validation (unknown algorithm, `#` in the key);
- static file serving and path traversal (`/static/../server.py` returns 404);
- the download guard (a checksum mismatch keeps nothing, and a run without a terminal never downloads).

## Project layout

```text
tenavu-tools/
├── README.md                  this file
├── LICENSE                    Apache License 2.0
├── NOTICE                     copyright and third-party notices
├── vendor/                    created on first run; holds the MuleSoft jar (ignored by Git)
└── secure-properties/
    ├── server.py              local server, jar check and download, calls the jar
    ├── index.html             the web page
    ├── test_server.py         unit tests
    └── static/
        ├── app.js             page logic
        ├── tokens.css         design tokens (only the ones the page uses)
        ├── favicon.svg        tenavu mark
        └── fonts/             Source Sans 3 and its licence
```

## Updating the pinned jar

`server.py` pins the jar by URL and SHA-256 (`JAR_URL` and `JAR_SHA256`). If MuleSoft publishes a new jar, the hash will no longer match. To update:

1. Download the new jar from the documentation page yourself, to a temporary folder.
2. Check it: run the tests against it, and encrypt and decrypt the documented test vector.
3. Compute its SHA-256 (`shasum -a 256 <file>`).
4. Update `JAR_URL` and `JAR_SHA256` in `server.py` in one change, and run the tests again.

## License and third-party material

This project is licensed under the **Apache License, Version 2.0**. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

- `secure-properties/static/tokens.css`: design tokens, under the Apache License 2.0 like the rest of the code.
- `secure-properties/static/favicon.svg` and the mark in `index.html`: the tenavu mark. It is **not** under the Apache License 2.0; see the tenavu [trademarks](https://github.com/tenavu/.github/blob/main/TRADEMARKS.md).
- `secure-properties/static/fonts/`: Source Sans 3, under the SIL Open Font License 1.1 (`OFL.txt` in that folder).
- The MuleSoft Secure Properties Tool is **not** part of this repository. It is downloaded from MuleSoft's documentation at the user's request, and it remains subject to MuleSoft's own terms.
