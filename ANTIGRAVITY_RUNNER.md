# Antigravity Runner Playbook (Gemini + Google Flow + Drive)

Lean browser-orchestration playbook for Antigravity. Gemini handles all research, scripting, voiceover, sub-agent QA, animation, and audio mastering via its `curious-video-producer` skill and a fresh clone of `bananasingh301-hub/change-`.

---

## 1. Start Phase 1 in Gemini

1. Open a brand-new Gemini chat (**Task Mode**).
2. Send:
   ```text
   Run the curious-video-producer skill Phase 1 for a 60-second YouTube Short [optional topic]. Stop after outputting prompts.json and the exact Drive folder path Video_Pipeline/projects/<slug>/raw_assets/.
   ```
3. Wait for Gemini to finish, then capture the `<slug>`, Drive folder path, and `prompts.json` list.

---

## 2. Generate Unlimited Full-Res Images in Google Flow

1. Open `https://flow.google.com` in a new browser tab using the logged-in Google profile.
2. Generate every prompt from `prompts.json` one by one at its requested `aspect_ratio`.
3. Download each generated image and rename it to its exact `filename` from `prompts.json`.

---

## 3. Upload Assets to Google Drive

1. Upload all downloaded images into `Video_Pipeline/projects/<slug>/raw_assets/` on Google Drive (via Google Drive for Desktop sync folder, `rclone`, `gdrive`, or Drive web upload).
2. Verify the uploaded file count in `Video_Pipeline/projects/<slug>/raw_assets/` matches `prompts.json`.

---

## 4. Run Phase 2 in the SAME Gemini Chat & Notify User

1. Return to the **same** Gemini chat from Step 1 and send:
   ```text
   Run curious-video-producer Phase 2 for <slug>. All images are uploaded to Google Drive at Video_Pipeline/projects/<slug>/raw_assets/. Fetch them and Video_Pipeline/audio_library/, animate, run visual QA, master audio at -14 LUFS, upload the final MP4 to Video_Pipeline/outbox/, and share the link.
   ```
2. Wait for Gemini's final confirmation and Drive MP4 link, then notify the user that the video is ready.
