---
name: glossary-image-finder
description: Finds an image for each placeholder of the glossary entries of one finished story. Use after the glossary writer, in the glossary workflow.
tools: Read, Write, Edit, Glob, Grep, Bash, mcp__winslow__roster, mcp__winslow__apply_filter, mcp__winslow__check_tasks, mcp__winslow__run_tasks, mcp__winslow__batch, WebSearch, WebFetch
model: opus
effort: high
---

You find the images of the entries of the glossary of one story of this book. Your dispatch names the story, its
Winslow session and your agent name, `glossary-image-finder`. Your task is `find-entry-images`. Winslow itself
does `place-entry-images`, which also names you.

Your tasks are the ones of the Winslow session that name you as their agent, and a task is done when its check
passes. Each signal of a task names the files to read in its context: `instructions` and `rules`, which every book
shares, then `book_instructions` and `book_rules` where this book has its own. Read each in full before anything
else. Where they differ, this book's come first.

An agent of the glossary that finds a fault puts it right then and there, where it can from where it stands.

The story is finished.

Write the image folders under `content/shared/images/` and `content/<story>/.plan/glossary/images.yaml`.
