# Optional: keep the latest CV on Google Drive

Only for a person whose `profile.yaml` has `drive.enabled: true`. It's off by default for everyone. Once they turn it on, it's a standing choice: every
successful build, small edits included, updates Drive without asking again.

**The shared link must keep working and always open the newest CV.** So the same Drive file gets new content. Never upload a new file and trash the old one
if the file's link has been shared: that breaks the link.

## The right way: a synced folder (Google Drive for desktop)
Overwriting a file in the synced folder makes Drive store a new version of the same file, with the same link and the same sharing.

Setup, once, by the person:
1. Install **Google Drive for desktop** (https://www.google.com/drive/download/) and sign in. Ask before downloading anything; the sign-in is theirs.
2. Find the CV's folder in the synced Drive. macOS: `~/Library/CloudStorage/GoogleDrive-<account>/My Drive/<folder>/`. Windows: usually `G:\My Drive\<folder>\`.
3. Put the full path of the PDF in `profile.yaml`. If the file's link is already shared, use that file's exact name:
   ```yaml
   drive:
     enabled: true
     sync_path: ~/Library/CloudStorage/GoogleDrive-<account>/My Drive/CV/My_CV.pdf
     file_url: https://drive.google.com/file/d/…/view     # the link they share
     folder_url: https://drive.google.com/drive/folders/…
   ```

After that the **build does it by itself** and prints `Drive   updated in place`. If it prints:
- `NOT uploaded yet`: the file is saved on their computer, but the Google Drive app is closed, so the link still opens the old CV. Offer to open the app
  (macOS: `open -g -a "Google Drive"`), or ask them to. It then uploads by itself: don't build again.
- `NOT updated`: tell the person what it says and fix it.

Don't fall back to an upload. A running app can still be paused, offline or signed out, so never say the link shows the new CV unless you checked: with a
Drive connector, look at the file after a minute (same file id, new size and time). Without one, ask them to open the link.

## Without a synced folder
A Drive connector can create and trash files, but it can't change a file's content, so every update gets a **new file link**. Use it only when:
- nothing has been shared yet (the first upload), or
- the person shares the **folder** link instead, which always shows the current CV, and has agreed to that.

Otherwise set `drive.pending: <file>`, offer the setup above, and leave the shared file alone. Another way that keeps the link: in Drive on the web, right-click
the file → **File information → Manage versions → Upload new version**.

Connector steps: stage the PDF in `<current working folder>/.drive-upload/` (it accepts only files inside the session's folders) · check that
`drive.folder_id` exists · create the file there (`contentMimeType: application/pdf`, `disableConversionToGoogleType: true`) · compare the size · trash the old
file only if its own link was never shared · record `current_file_id`, `current_file_url` and `published` · delete the staging copy.

Never change sharing settings unless the person explicitly asks. Never put one person's CV in another person's Drive. If Drive fails, the local build still
counts: say what failed.
