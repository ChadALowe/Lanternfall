# Lanternfall on a phone

`app/` wraps the game in a small native app for Android and iPhone, using Capacitor. The game files live inside the app, so it plays with no internet connection. The app asks for no personal permissions and sends nothing anywhere.

## Android

You need Node 22 or newer, Java 21, and the Android SDK (Android Studio installs both of the last two).

```
npm install
cd app
npm install
npm run apk
```

The finished file is `app/android/app/build/outputs/apk/debug/app-debug.apk`. Copy it to an Android phone (version 7 or newer) and open it. The phone will ask you to allow installs from that source the first time.

That file is a test build. To sell or share it on Google Play you need:

1. A Google Play developer account, in your own name or company.
2. A signing key, which Android Studio makes for you (Build, Generate Signed App Bundle). Keep it safe: every future update must be signed with the same key. Never put it in this repository.
3. The signed bundle uploaded in the Play Console, with a description, screenshots and the content questionnaire.

## iPhone

Apple only lets iPhone apps be built on a Mac, so this part has to happen there.

1. On the Mac, install Xcode from the App Store, then Node 22 or newer.
2. In a terminal: `npm install`, then `cd app && npm install && npm run sync`.
3. Open `app/ios/App/App.xcodeproj`. Under Signing & Capabilities, choose your Apple ID as the team.
4. Plug in the iPhone, choose it at the top of the window, and press Run. A free Apple ID is enough to try it on your own phone.
5. For the App Store or TestFlight you need the paid Apple Developer Program, then Product, Archive, Distribute App.

## Before the first store release

- `appId` in `app/capacitor.config.json` is `com.lanternfall.game`. It can never change after release, so pick your own first. Also change it in `app/android/app/build.gradle`, `app/android/app/src/main/res/values/strings.xml`, the folder that holds `MainActivity.java`, and Xcode's Bundle Identifier.
- Set the version in `app/android/app/build.gradle` (`versionCode` goes up by one every upload) and in Xcode.
- Check that the name Lanternfall is free to use in the stores where you want to sell it.

## After changing the game

`npm run sync` in `app/` copies the newest game into both apps. `npm run icons` redraws the icon and the loading picture from `art/appicon.py`.
