# Test this checkout in Claude desktop

Draft procedure for ticket 03. Desktop verification is pending: Computer Use
returned `Computer Use was not approved to use Claude`. No desktop settings
were changed during preparation.

Use the Code tab with a native Windows Local session. The session's bundled
Claude Code must be v2.1.280 or later. Keep the published
`starterkit@starterkit` installed and enabled.

## Switch to this checkout

1. Open the Local environment's editor from the environment selector's gear.
   In the newer layout, create or edit a saved Local environment and open
   Environment variables. Record any existing `CLAUDE_CODE_PLUGIN_DIRS` value.
2. Add this line, with no surrounding quotes:

   ```text
   CLAUDE_CODE_PLUGIN_DIRS=C:\Users\gjand\Workstation\Foldrer\1-1 AI Assisted\improve-native-skills\improvement-starterkit
   ```

   If the variable already lists other plugins, preserve those paths and append
   this checkout using `;`, the Windows separator. Avoid another starterkit copy.
3. Save the environment and start a fresh session from it, selecting the folder
   that holds the tickets. The plugin path remains the absolute path above.
4. Type `/starterkit:guide` in the command picker. Confirm it is available.
   Invoke it and ask Claude to report the loaded skill's base directory.
   Require the checkout path above before using a launch block.

Session plugins override a same-named marketplace plugin. Both copies currently
declare version `0.1.3`, so a version label alone cannot prove the source.

## Reload after an edit

In the checkout-backed desktop session, run `/reload-plugins`. If it defers the
reload for prompt-cache cost, run `/reload-plugins --force`. Check the command
picker again. If the desktop build does not expose reload, start a fresh session
from the same Local environment and verify the loaded base directory again.

## Switch back to published

Restore the environment's original `CLAUDE_CODE_PLUGIN_DIRS` value, removing only
this checkout. If it was absent originally, remove that variable. Save and start
a fresh session. Invoke `/starterkit:guide` and require its base directory under
`C:\Users\gjand\.claude\plugins\cache\starterkit\starterkit\0.1.3\`.

## Required desktop verification

1. Save the exact original `description` in
   `skills/engineering/guide/SKILL.md`. Append `desktop-check-03` to that
   description only. Reload using the step above and confirm the desktop command
   picker shows the marker. Restore the original bytes and reload again. Confirm
   the marker disappears and the loaded base directory remains the checkout.
2. Run switch-back and verify the published base directory. Run switch-to-checkout
   again and verify the checkout base directory. Leave desktop on the checkout.

Record actual observations before resolving ticket 03. A CLI load check does not
establish that a desktop session loaded the checkout.

## Sources

- [Plugin environment variable and reload](https://code.claude.com/docs/en/plugins/create#load-plugins-from-an-environment-variable)
- [Windows path separator](https://code.claude.com/docs/en/env-vars)
- [Desktop Local environment editor](https://code.claude.com/docs/en/desktop#set-environment-variables-for-local-sessions)
- [Plugin source precedence](https://code.claude.com/docs/en/plugins/loading#name-conflicts)
