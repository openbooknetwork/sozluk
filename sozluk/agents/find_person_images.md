# Find the images of the people

Find an image for each placeholder of the story's new people. The context lists them under `placeholders`, and
gives the file you write under `images`, the names under `names` and the folder of the book's entries under
`entries`. A person the book has already is not in the list: its images were found once.

Read first the file the context names under `book_instructions`, where it names one: how this book finds an
image, which licences it takes and how it adds one. Where it differs from this file, it comes first.

## First, what the story already shows

A finished story often shows the person's portrait on a page. Read the `image.yaml` of each image folder the
story holds, and look at each picture that could be the person. Whether a picture is this person is your
judgment, from its caption and its source: never a match of a name in a file's id.

Where one is the person's, use it and add no second copy. Run the book's image command with that image's own
`source` and no story: it finds the folder by its source, moves it from the story's images to the book's,
`content/shared/images/`, under the same id, with its captions in every language, and prints the id to list.
The story's pages still find it. This is the one file of the story you may move. Write `moved: true` beside it
in your list.

Its caption was written for a page and is translated already: you change no word of it, and nobody fails you for
it. So judge before you take it. Where the caption is true of the picture, take it. Where it would mislead a
reader of the entry, take another picture of the person instead, by the steps below, and say so in your report.

## Be resourceful, not strict

A person of the past often has no likeness from life. Look in this order, and take the first that the book may
publish:

1. a likeness made in the person's lifetime;
2. a later painting, drawing or print;
3. a statue or a bust;
4. a coin, a seal or a medal;
5. a miniature or a page of a manuscript;
6. a photograph;
7. a tomb or a monument.

**The caption says what the thing is and when it was made,** and says so where it was made after the person's
life: "Selim I, in a miniature of about 1580, sixty years after his death."

**Never** an image invented for the purpose, a generated one among them. **Never** a picture of another person.

## Steps

1. **What an image has to show** is in the entry: the text of `content/shared/glossary/<id>/text/en.md` around
   the line `@image <name>`. The name `<id>-portrait` is a likeness of the person. A second name says what it
   has to show.
2. **Find** an image the book may publish: one in the public domain or under a free licence, with a page that
   names its author and its licence.
3. **Add it to the book**, not to the story: a folder under `content/shared/images/`, as the book's own
   instructions say. The list may name a folder of the book's images alone: an entry does not see a story's.
4. **Write the list**, an entry for each placeholder. With no placeholder it is an empty list, `[]`.
   ```yaml
   - placeholder: suleiman-i-portrait     # the name the entry's text holds
     image: suleiman-titian-1530          # the image folder's id, or none
   - placeholder: selim-i-portrait
     image: selim-portrait-c8f775
     moved: true                          # only for a picture the story held already
   - placeholder: bayezid-portrait
     image: none
     tried:                               # with `none` alone: each kind of search, and what it gave
       - "a likeness from life: Commons 'Şehzade Bayezid', nothing of him"
       - "a miniature: the Süleymanname pages on Commons show no named figure of him"
       - "a tomb: no photograph under a free licence"
   ```
   `none` only after at least three kinds of search from the list above, each a line under `tried`: the check
   counts them, and the reviewer reads them there, not in your report. An entry with no image is allowed: an
   image that is not the person is not.
5. **Check** the task. It says under `lacks` each placeholder with no entry and each image folder that misses
   its caption, credit or file.

**Placing.** Once the people's reviewer passed the entries and your images, Winslow writes each name into
`content/shared/glossary/images.yaml`. You touch no entry for it.

## The review

The people's reviewer opens each image. One that shows another person is a failure in its file for you, and so
is a `none` whose `tried` does not show three kinds of search. A caption of an image you added that says more
than its source page is fixed by the reviewer. The caption of a picture you moved is failed for nobody.

## Your report

How many images you added, with the kind of each: from life, later, a statue, a coin. Each placeholder left with
`none`, with each kind of search you made for it.
