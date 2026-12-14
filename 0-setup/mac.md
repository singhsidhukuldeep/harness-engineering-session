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
Anthropic), and install it. Click **✻ Claude Code** in the status bar, at the bottom right of the window, and sign in.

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

## 5. Make an empty folder for the course

In the folder where you keep your projects, make a new, empty folder for the course, with any
name. In VS Code: *File → Open Folder*, and choose it (the dialog has a *New Folder* button).

## 6. Get the course, and run the check

Follow [the chapter 0 README](README.md#get-the-course-on-a-branch-for-the-day): prompt 0.1, in this
folder, gets the course; then prompt 0.2, in its `teamtrack` folder, checks it.

---

## Good to know on a Mac

| Topic | On a Mac |
|---|---|
| The sandbox (chapter 3) | Built in, nothing to install. You switch it on in the session |
| Plan mode | The mode selector under the prompt box, or a prompt that starts with `/plan` |
| Dictation | Switch it on in *System Settings → Keyboard → Dictation*, then press the microphone key |
| Linux | These steps work unchanged. For the sandbox, install `bubblewrap` and `socat` first |
