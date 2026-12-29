# Save a phone number

A user saves one number and starts typing again.

## Sub-features

- Save confirmation, blocked input, first accepted edit and persisted number.

## How a user reaches it

Use the Phone textbox and Save button on /slow and /fixed.

## How to drive it

1. Open /slow. Confirm the baseline and record all file modification times. Fill Phone with 202-555-0199.
2. Click Save and immediately press 7 every 25 ms until one digit appears. Stop after the first accepted key or 240 attempts. Capture the save response, activity list, disk JSON and screenshot before navigation.
3. Check for a blocked key, zero failures, Save complete and then the first accepted edit showing 202-555-01997. Record each time. Reopen the URL and require 202-555-0199.
4. Repeat steps 1 through 3 on /fixed.
5. **Proof.** Compare every field with baseline. Only ID 1's phone changed in each version. Changed file times and written IDs cover 1 through 50 on slow and only 1 on fixed. Both control books equal baseline. Confirm earlier accepted input on fixed.

## Gotchas

The final 7 is unsaved. An attempt after completion cannot prove blocking.
