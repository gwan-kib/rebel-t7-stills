# Returning to normal operation

This project's desktop tools never communicate with the camera or edit a card. After the documented steps simply use the camera as before. Closing the simulator, moving a photo or removing the project has no effect on Canon firmware.

## Desktop trouble

Use [Ubuntu on Windows](windows.md) or your Linux terminal for Bash commands. The commands `cancel`, `reset`, `save` and `quit` below belong inside the [simulator](README.md).

- **A result already exists.** Choose a new destination. Outputs are never intentionally overwritten. The one mutable preferences file is `t7still.cfg` in a lab working directory.
- **Interrupted processing or full disk.** Keep originals. Confirm that the last result opens and its report is complete. A killed process can leave a temporary file. Inspect its location and name before deleting only your own throwaway outputs. Repeat into a fresh directory on a local filesystem with hard links.
- **Invalid configuration.** Preserve the bad file separately for diagnosis. Open a new empty lab directory, enter `reset` then `save`. A stale `t7still.new` blocks saving in the old directory. The lab refuses invalid values and never arms on load.
- **Active simulated sequence.** Enter `cancel`. Closing standard input also cancels a pending sequence. On restore failure the sequence engine locks further starts in that instance. A real hardware restore has never been established.

## If something was already changed outside this project

Card contents, card boot metadata, body boot flags and Canon firmware are different things. Deleting files or formatting a card cannot be relied upon to undo a persistent body change. Removing required files from an already modified setup could change startup behaviour. There is no validated reversal here.

If a different port was installed or startup is abnormal, stop experimenting. Preserve the original card and the details of what was changed. Use the exact project's verified reversal documentation for that version or seek Canon service. No button sequence, battery trick, reflash, boot flag procedure or recovery file has been validated for this port. Never interrupt an existing firmware update on the basis of this guide.
