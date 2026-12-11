# Test a checkout in Claude desktop

Load a local checkout of this plugin in Claude desktop's Code tab instead of the
published copy, then switch back. Use a native Windows Local session whose
bundled Claude Code is v2.1.280 or later. Keep the published
`starterkit@starterkit` installed and enabled.

Below, `<checkout>` is the absolute path of your `improvement-starterkit/`
folder, and `<version>` is the `version` in its `.claude-plugin/plugin.json`.

## Switch to the checkout

1. Open the Local environment's editor from the environment selector's gear.
   In the newer layout, create or edit a saved Local environment and open
   Environment variables. Record any existing `CLAUDE_CODE_PLUGIN_DIRS` value.
2. Add this line, with no surrounding quotes:

   ```text
   CLAUDE_CODE_PLUGIN_DIRS=<checkout>
   ```

   If the variable already lists other plugins, keep those paths and append
   the checkout using `;`, the Windows separator. Avoid a second starterkit copy.
3. Save the environment and start a fresh session from it, selecting the folder
   that holds your tickets. The plugin path stays `<checkout>`.
4. Type `/starterkit:guide` in the command picker and confirm it is available.
   Invoke it and ask Claude to report the loaded skill's base directory.
   It must be under `<checkout>` before you use a launch block.

Session plugins override a same-named marketplace plugin. The checkout and the
published copy can declare the same `<version>`, so a version label alone does
not prove which one loaded.

## Reload after an edit

In the checkout-backed desktop session, run `/reload-plugins`. If it defers the
reload for prompt-cache cost, run `/reload-plugins --force`. Check the command
picker again. If the desktop build does not offer reload, start a fresh session
from the same Local environment and check the loaded base directory again.

## Switch back to published

Restore the environment's original `CLAUDE_CODE_PLUGIN_DIRS` value, removing only
the checkout. If it was absent originally, remove the variable. Save and start
a fresh session. Invoke `/starterkit:guide` and check that its base directory is
under `%USERPROFILE%\.claude\plugins\cache\starterkit\starterkit\<version>\`.

## Prove the desktop loaded the checkout

A CLI load check does not show that a desktop session loaded the checkout.

1. Save the exact original `description` in
   `skills/engineering/guide/SKILL.md`. Append a marker such as `desktop-check`
   to that description only. Reload as above and confirm the command picker
   shows the marker. Restore the original bytes and reload again. Confirm the
   marker is gone and the loaded base directory is still the checkout.
2. Switch back and check the published base directory. Switch to the checkout
   again and check the checkout base directory.

## Sources

- [Plugin environment variable and reload](https://code.claude.com/docs/en/plugins/create#load-plugins-from-an-environment-variable)
- [Windows path separator](https://code.claude.com/docs/en/env-vars)
- [Desktop Local environment editor](https://code.claude.com/docs/en/desktop#set-environment-variables-for-local-sessions)
- [Plugin source precedence](https://code.claude.com/docs/en/plugins/loading#name-conflicts)
