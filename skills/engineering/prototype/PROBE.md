# Probe

The smallest script that exercises one behaviour of an existing library, API or tool. The observation is the test: what the script prints settles the question.

## When this is the right shape

- "Does `Intl.NumberFormat` round a half up or to even?"
- "What does this endpoint return for an empty list?"

For a question about how something unbuilt should work or look, pick again from the [SKILL](SKILL.md)'s branches.

## Process

### 1. Write the smallest script

Inside an effort, save it in the effort's Scratch folder (`.scratch/<effort>/`); outside one, in OS temp. Put the question in its first line. Call the real library, API or tool with inputs that split the possible answers, and print each observed value beside its input.

### 2. Run it

One command. When the output surprises you, change the input and rerun; the last run is the evidence.

### 3. Capture the command and output

Record the command and `<script path>: <output>`:

- in the Interview log's Facts found while an interview runs;
- in the Issue the probe answers;
- in the reply outside an effort.

No throwaway branch and no commit: the record is the capture.

## Anti-patterns

- **Mocking the thing under question.** Call the real one, on this project's version.
- **Growing it into a test suite.** One behaviour per probe.
