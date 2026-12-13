# Setup on a Mac

About 15 minutes. Do the steps in order, in the **Terminal** app.

## 1. Git

```shell
git --version
```

If a window offers to install the command line developer tools, accept it and wait for it to
finish. If a version number prints, you already have Git.

## 2. VS Code

Download and install it from https://code.visualstudio.com/. If you already have it, update it:
the Claude Code extension needs version 1.94 or newer.

## 3. Claude Code

**The extension.** In VS Code, open Extensions (`Cmd+Shift+X`), search for **Claude Code** (by
Anthropic), and install it. Click the Claude icon at the top right of the editor and sign in.

**The command line** (chapter 5 needs it):

```shell
curl -fsSL https://claude.ai/install.sh | bash
```

Open a new Terminal window and check:

```shell
claude --version
```

## 4. uv

```shell
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Open a new Terminal window and check:

```shell
uv --version
```

## 5. Get the course

In Terminal, go to the folder where you keep your projects, then:

```shell
git clone https://github.com/singhsidhukuldeep/harness-engineering-session.git
cd harness-engineering-session/teamtrack
uv sync
uv run pytest
```

`uv run pytest` must end with **`144 passed`**.

## 6. Open the project and run the check

In VS Code: *File → Open Folder* → the `teamtrack` folder inside `harness-engineering-session`. Then do
[the check in the chapter 0 README](README.md#the-check-the-same-on-windows-and-mac).

---

## Good to know on a Mac

| Topic | On a Mac |
|---|---|
| The sandbox (chapter 3) | Built in, nothing to install. You switch it on in the session |
| Plan mode | The mode selector under the prompt box, or a prompt that starts with `/plan` |
| Dictation | Switch it on in *System Settings → Keyboard → Dictation*, then press the microphone key |
| Linux | These steps work unchanged. For the sandbox, install `bubblewrap` and `socat` first |
