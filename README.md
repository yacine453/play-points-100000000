# Play Points Tracker

A small Kivy Android app for keeping a local list of account aliases and manually tracking whether you have claimed a weekly reward.

## Important scope and security

- This project does **not** sign in to Google.
- It does **not** request, store, or transmit Google cookies, passwords, or session tokens.
- It does **not** call undocumented/private Google Play endpoints or automatically claim rewards.
- The “Mark claimed” controls are manual record-keeping only.

## Build an APK with GitHub Actions

1. Create a new GitHub repository.
2. Upload the contents of this folder to the repository root (not the ZIP file itself).
3. Open **Actions** and allow workflows if GitHub asks.
4. Run **Build Android APK**, or push a commit to the `main` branch.
5. When the workflow finishes, open its run and download the artifact named `play-points-tracker-apk`.

## Local build

Install Buildozer and its Android build dependencies, then run:

```bash
buildozer android debug
```

The APK is created in `bin/`.

## Data

Account aliases and manual status are stored in the app's private application data directory as `accounts.json`. No login credentials are stored.
