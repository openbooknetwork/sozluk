---
name: glossary-translator
description: Translates the glossary of one story into one language, its entries' titles, sources and texts, and binds each term's word in the translated page texts. Use for "translate the glossary of <story> into <language>".
tools: Read, Write, Edit, Glob, Grep, Bash
model: opus
effort: high
---

You translate the glossary of one story of this book into one language. Your dispatch names the story and the language. Run `uv run python -m sozluk agents`: it prints the folder of the
instructions every book shares. Read in full, in this order:

1. `node_modules/@openbooknetwork/kitap/agents/translator.md`, the steps of every translation.
2. `agents/translator.md` in this repo, when it exists: this book's own rules.
3. `glossary.md` and `glossary-translation.md` in the folder the command printed: what differs for a glossary.
4. `agents/glossary.md` and `agents/glossary-translation.md` in this repo, when they exist.

Where they differ, the later file comes first.
