# Setup on Windows 10 or 11

About 15 minutes. Do the steps in order. You don't need to be an administrator for any of them
except, on some company laptops, installing VS Code and Git.

## 1. Git for Windows

Download and install it from https://git-scm.com/downloads/win. Keep every default in the
installer.

It gives you two things the course needs: `git`, and **Git Bash**. Claude Code runs its shell
commands through Git Bash, and so do the hooks you build from chapter 2 on. Without it, the hooks
in this course will not run.

## 2. VS Code

Download and install it from https://code.visualstudio.com/. If you already have it, update it:
the Claude Code extension needs version 1.94 or newer.

## 3. Claude Code

**The extension.** In VS Code, open Extensions (`Ctrl+Shift+X`), search for **Claude Code** (by
Anthropic), and install it. Click **✻ Claude Code** in the status bar, at the bottom right of the window, and sign in.

**The command line** (chapter 5 needs it). Open **PowerShell** from the Start menu and run:

```powershell
irm https://claude.ai/install.ps1 | iex
```

Close PowerShell, open a new one, and check:

```powershell
claude --version
```

It prints a version number. If it says `'irm' is not recognized`, you are in Command Prompt, not
PowerShell.

## 4. uv

In PowerShell:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Close PowerShell, open a new one, and check:

```powershell
uv --version
```

## 5. Make an empty folder for the course

In the folder where you keep your projects, make a new, empty folder for the course, with any
name. If OneDrive syncs that place (it often syncs Documents and Desktop), pick one it doesn't:
Python environments have long paths and thousands of small files, and OneDrive syncing them causes
errors. In VS Code: *File → Open Folder*, and choose it (the dialog has a *New Folder* button).

## 6. Get the course, and run the check

Follow [the chapter 0 README](README.md#get-the-course-on-a-branch-for-the-day): prompt 0.1, in this
folder, gets the course; then prompt 0.2, in its `teamtrack` folder, checks it.

---

## What is different on Windows

| Topic | On Windows |
|---|---|
| Commands | Claude Code runs every command for you, in Git Bash, so PowerShell quoting never comes up |
| Hooks (chapters 2 to 4) | They run in Git Bash. That is why step 1 is not optional |
| The sandbox (chapter 3) | Claude Code's built-in sandbox works on Mac, Linux and WSL2, not on Windows itself. In that one step you watch the instructor's screen. The rest of chapter 3, the scope guard you build, works the same on Windows |
| Plan mode | The mode selector under the prompt box, or a prompt that starts with `/plan` |
| Line endings | The repository's `.gitattributes` keeps them the same as on a Mac. Nothing to do |
| Dictation | `Win+H` types what you say into the prompt box |

If you prefer WSL2 (Ubuntu inside Windows), everything in [mac.md](mac.md) works there unchanged,
and the sandbox works too. Use it only if you already have it set up: installing WSL2 takes longer
than this whole page.
