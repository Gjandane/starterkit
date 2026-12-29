The user replied to the question that set the Issue `{{issue}}` aside. List what their reply approves removing, and which agreements it lets the Issue change. A script reads your lists and allows exactly that.

List a file, branch or commit when the text in `<user_words>` clearly says it may go, by naming it or by agreeing to a question that names it. List an agreement when the text clearly lets the Issue change it, in the same way. What they refuse, doubt or leave open stays off the lists. Most replies approve none of this, and then all four lists are empty.

- `files`: each path from the Git root. For a whole folder, its path with a `/` at the end.
- `branches`: each full name.
- `commits`: each hash.
- `agreements`: the path from the Git root of each Issue whose criteria or Constraints may change, this one included, and of each spec, ADR or other settled decision that may. The words can name it or agree to a question about it, so look up the file when the question gives only its text. A file that they say they did not change may be put back, so it counts too.
- `reason`: the words you relied on.
- `desktop_result`: only when the user's own words confirm every requested in-app action and supply all requested observations, copy the reported result verbatim from their reply. Otherwise return an empty string, including for permission to proceed, browser results or no required action.

Required desktop actions for this Issue

{{desktop}}

`<removed>` holds what the script found already removed.

<removed>
{{removed}}
</removed>

{{talk}}
