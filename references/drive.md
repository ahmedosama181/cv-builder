# Optional: publish the latest CV to Google Drive

Only when the person asks for it, and only if a Google Drive connector is connected in their Claude app. It's off
by default for everyone.

Setup, once:
1. Ask for the folder name (default "CV").
2. Create the folder in **their** Drive.
3. Record `drive: {enabled: true, folder_id, folder_url}` in their `profile.yaml`.

After each successful build:
1. **Stage.** The connector accepts only files inside the session's folders. Copy the PDF to
   `<current working folder>/.drive-upload/`.
2. **Upload** with the connector's create-file tool: `parentId` = folder_id, PDF mime type, no conversion.
3. **Verify** that the returned size equals the local file size. If it doesn't, trash the new upload, keep the old one,
   and report it.
4. **Replace.** Trash the previous file (`drive.current_file_id`), only if the connector reports it can.
   Trashing is reversible for 30 days; never delete permanently.
5. **Record** `current_file_id`, `current_file_url` and `published` in the profile. Delete the staging copy.

If anything fails, the local build still counts. Say which step failed and set `drive.pending: <file>`. Never change
sharing settings unless the person explicitly asks. Never upload one person's CV to another person's Drive.
