# Find the images of the entries

Find an image for each placeholder of the story's entries. The context lists them under `placeholders`, and gives
the file you write under `images`, the list of terms under `list` and the folder of the book's entries under
`entries`.

Read first the file the context names under `book_instructions`, where it names one: how this book finds an image,
which licences it takes and how it adds one. Where it differs from this file, it comes first.

## Steps

1. **What an image has to show** is in the entry: the text of `content/shared/glossary/<id>/text/en.md` around the
   line `@image <name>`. No plan names these images. It shows the thing in general, and no event of a story that
   binds the entry.
2. **Find** an image that shows that thing and that the book may publish: one in the public domain or under a free
   licence, with a page that names its author and its licence.
3. **Add it to the book**, not to the story: an entry serves every story, so its image is the book's, a folder
   under `content/shared/images/`. `kitap image <file> <name> --caption … --credit … --source …` makes the folder.
   The caption says what the image shows and no more than its source page does.
4. **Write the list**, an entry for each placeholder. With no placeholder it is an empty list, `[]`.
   ```yaml
   - placeholder: corvus-model          # the name the entry's text holds
     image: corvus-reconstruction       # the image folder's id
   ```
   Every entry has an image. Where the thing itself has no free image, take the nearest that serves: a later
   reconstruction, a drawing or a diagram, a document or a map, a portrait of the person the idea is tied to.
   `none` is the last resort, for a placeholder you searched for in at least three ways and found nothing a book
   may publish: it leaves the entry without its image, so say in your report what you searched for.
5. **Check** the task. It says under `lacks` each placeholder with no entry and each image folder that misses its
   caption, credit or file.

**Placing.** Once the glossary reviewer passed the entries and your images, Winslow writes each name into
`content/shared/glossary/images.yaml`, and each placeholder then shows its image. You touch no entry for it.

**Who finds it fixes it.** A fault of an entry that you meet, a date its own source gives otherwise, a misspelt
name, you put right in the entry's text, and say so in your report: the reviewer then reads the entry again. You
move no binding and no `@image` line.

## The review

The glossary reviewer checks your images, and fixes a caption it can. An image that shows the wrong thing is a
failure in its file for you: put it right with another image.

## Your report

How many images you added, each placeholder left with `none` with what you searched for, and each caption whose
date or subject you could not confirm from the image's source page.
