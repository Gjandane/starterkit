# Visuals

A visual helps the user picture a choice. The question itself stays complete in the message text: number, letters, headlines, explanations, pick and reason. Write each explanation so that it says the difference in words, and the user can answer without the picture.

## Pick the form

Take the first row that fits. Go by what this session can do now: which tools it has, and what the chat has shown. The product's name settles nothing, because one product can draw in some sessions and not in others.

| Situation | What the user gets |
| --- | --- |
| The user asks for HTML | The [HTML file](#html-file) |
| The session has a way to show a picture in the chat | The picture, in the chat |
| It has none, and a text diagram gets too complex | A text diagram of the part that decides the choice, and an offer of the HTML file |
| It has none | A text diagram |

A **text diagram** is plain characters in a code block, readable as typed. Diagram source such as Mermaid is code to a chat that cannot draw. A text diagram gets too complex when it needs lines that cross, or more than about 80 characters across or 20 lines down.

Put the visual between the context line and the choices. Draw every choice the same way, and label each one with its letter:

```
a)  guest books --> guest picks a table --> confirmed
b)  guest books --> confirmed --> host picks a table on arrival
```

Make the offer a line after the pick: "Say `html` to get this as a file you can open." It is no question of its own, so `yes` still accepts the pick.

## HTML file

The file is a throwaway: one self-contained page that opens from disk with no network. Write it in the effort's Scratch folder. Outside an effort, write it in a new folder under the system's temp folder, at the path the system reports for it, and leave the project as it was. A caller without an Interview log can use it too.

Then send the file's full path and the whole question again, with the same number, letters, explanations, pick and reason. The page uses those same letters and explanations. The user answers in the chat.

## Clickable choices

When the chat offers clickable choices, you may add them to the question. Give them the same letters, explanations and order as the text, also when the control wants the recommended choice first. A typed reply counts the same as a click. In any other chat, the text is the whole question.
