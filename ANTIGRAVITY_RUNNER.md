# Antigravity Runner — Google Flow + Drive Bridge

Lean browser-orchestration playbook for Antigravity. Canonical rules live in `GEMINI.md`.

## 1. Run Phase 1 in Gemini
1. Open Gemini (`@curious-video-producer`) and send:
   ```text
   Run curious-video-producer Phase 1 for Format A (or B/C) on <topic or auto-pick>. Output the slug, Google Drive raw_assets path, and prompts.json.
   ```
2. Capture `<slug>`, the Drive folder `Video_Pipeline/projects/<slug>/raw_assets/`, and `prompts.json`.

## 2. Generate Images in Google Flow
1. Open `https://flow.google.com` in the logged-in Google profile.
2. Generate every prompt from `prompts.json` in order at its specified `aspect_ratio`:
   - **Plates:** Photorealistic DSLR environments (no reference image).
   - **Character Base Sheet (`3x3` talking or `4x4` head sheet):** Generate first (no reference image).
   - **Character Action Sprite Sheets (`4x3` walk/action):** Attach the character's base sheet listed in `reference_image` so face, outfit, and lighting stay locked.
3. Download each image as PNG or JPG (`< 10 MB`) and rename it to its exact `filename` from `prompts.json`.

## 3. Upload Assets to Google Drive
1. Upload all downloaded images into `Video_Pipeline/projects/<slug>/raw_assets/`.
2. Confirm file count matches `prompts.json`.

## 4. Run Phase 2 in the SAME Gemini Chat
1. Send:
   ```text
   Run curious-video-producer Phase 2 for <slug>. All images are uploaded to Video_Pipeline/projects/<slug>/raw_assets/. Fetch them and Video_Pipeline/audio_library/, slice expression and full-body sprite sheets, pass Stage 7.5 Asset QC, validate and render (photorealistic DSLR + auto character DoF blur, zero flag sway, collar-welded heads, <= 2 props/scene, <= 2.0s ceiling), master audio at -14 LUFS (-11.5 dB audible BGM), pass Stage 9.5 Full-Video QA, upload the final MP4 to Video_Pipeline/outbox/, and share the link.
   ```
2. If Gemini pauses at Stage 7.5 with `regen_prompts.json`, regenerate only the flagged files in Flow, overwrite them in Drive, and reply: `Regenerated and uploaded the flagged assets—resume Phase 2.`
3. Share the final Drive MP4 link and `pinned_comment.txt` with the user.
