# Open-source app samples

These are screenshots of Simulator builds running in an attrapp device: iPhone 18 Pro,
iOS 27.2, with `attrapp light DEVICE empty`. Checked on 11 December 2026 with Xcode 27.2.
All six apps in the gallery use unchanged upstream source. The earlier adapted 2048 test is
retained below as a historical result; it is no longer a gallery sample.
Checks used HID taps and visual inspection of screenshots;
they are UI smoke checks, not the apps' XCTest suites or a claim of full compatibility.

| App | Source revision | Source license | Result |
| --- | --- | --- | --- |
| [NetNewsWire](https://github.com/Ranchero-Software/NetNewsWire) | [e0780be](https://github.com/Ranchero-Software/NetNewsWire/tree/e0780be604470300665e4ee392108d710481b1fd) | MIT | Feed subscription, list/article navigation, remote photograph, light/dark appearance and relaunch passed. |
| [Ice Cubes](https://github.com/Dimillian/IceCubesApp) | [98098b9](https://github.com/Dimillian/IceCubesApp/tree/98098b9c4b5928f89f338203193c2bf40ab7f38c) | AGPL-3.0 | Server discovery sheet, anonymous timeline, settings/profile navigation, keyboard input, light/dark appearance and relaunch passed. |
| [Go Map!!](https://github.com/bryceco/GoMap) | [69b8a83](https://github.com/bryceco/GoMap/tree/69b8a83b54f541220be616b438ab0da9b3b76343) | ISC | Map tiles, location deep link, panning and relaunch passed. No edits uploaded. |
| [Wikipedia](https://github.com/wikimedia/wikipedia-ios) | [0ef95c2](https://github.com/wikimedia/wikipedia-ios/tree/0ef95c2ed99ee1f157434e37a372af7f629f0576) | MIT | Onboarding, article loading, photographs, contents navigation, saved state and relaunch passed. |
| [Pocket Casts](https://github.com/Automattic/pocket-casts-ios) | [0f797be](https://github.com/Automattic/pocket-casts-ios/tree/0f797be3a7fb496ff4fd09d2813c4b7d230cd46e) | MPL-2.0 | Anonymous search, show artwork/details, following and relaunch passed. Media downloads have limitations below. |
| [FSNotes](https://github.com/glushchenko/fsnotes) | [e91d319](https://github.com/glushchenko/fsnotes/tree/e91d3190e6f34575205c2eb1b91fc2ef03dfa716) | MIT | Note creation, typing, local Markdown editing, web preview and reopening passed. |

## What was checked

**NetNewsWire** (`showcase-nnw-device-1`): launch, download default feeds, add NASA and NASA Image of
the Day through the app's Add Feed sheet, open the Image of the Day list, and tap the Carina Nebula
article. Its photograph downloaded and rendered. Switch to dark appearance, terminate and relaunch;
the article was restored and returning to the list retained its read state.

**Ice Cubes** (`showcase-ice-device-1`): launch and load server suggestions, dismiss Add Account to
read the anonymous trending timeline, open Settings, Icons, Instance Info, and the Mastodon profile.
Switch appearance, dismiss the account sheet that appears again, terminate and relaunch. Type `m`
in Instance URL with the onscreen keyboard, delete it, and drag the list to dismiss the keyboard.
The sheet also loaded correctly after relaunch. No Mastodon account was used.

The dedicated device had 217 background jobs disabled and was shut down after the checks. The first two apps needed no regular-Simulator control. The second batch used the same device
in regular mode to investigate failures separately from the successful flows. No app-specific memory benchmark was taken;
the memory charts elsewhere are separate measurements.

**Not checked:** authenticated feeds or Mastodon accounts, posting, sync, background refresh, widgets,
extensions, purchases, accessibility, rotation, or prolonged use. Notification prompts appeared;
notification delivery was not tested. Reader extraction needing private service keys was not tested.

## Reproduce the builds

Use the pinned revisions above, the project's shared scheme (`NetNewsWire-iOS` or `IceCubesApp`),
Debug, the `iphonesimulator` SDK, a generic iOS Simulator destination, and a fresh derived-data folder.
Use `CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO`; `ARCHS=arm64 ONLY_ACTIVE_ARCH=YES` selects
Apple Silicon. Install the resulting original `.app` with `xcrun simctl install`.

NetNewsWire needs its upstream `buildscripts/updateSecrets.sh` run **before** xcodebuild, even when
no service keys are supplied. This build used `ORGANIZATION_IDENTIFIER=org.attrapp.showcase`, an
empty `DEVELOPMENT_TEAM`, and `DEVELOPER_ENTITLEMENTS=-dev`. Ice Cubes needs its documented local
`IceCubesApp.xcconfig`: an empty `DEVELOPMENT_TEAM` and `BUNDLE_ID_PREFIX = org.attrapp.showcase`.

## Screenshots and credits

| Tracked picture | Original capture | Content |
| --- | --- | --- |
| [Feed](pictures/netnewswire-feed.webp) | `showcase-nnw-device-1/iotd-list.png` | NASA Image of the Day feed in NetNewsWire |
| [Article](pictures/netnewswire-article.webp) | `showcase-nnw-device-1/nebula-loaded.png` | NASA's Carina Nebula article and photograph in NetNewsWire |
| [Servers](pictures/ice-cubes-servers.webp) | `showcase-ice-device-1/servers-light-final.png` | Ice Cubes' server suggestions, including Mastodon server artwork |
| [Keyboard](pictures/ice-cubes-keyboard.webp) | `showcase-ice-device-1/relaunch.png` | Ice Cubes' account sheet and the iOS keyboard after relaunch, in dark appearance |

The captures are resized to 402 pixels wide and encoded as WebP by `site/collect.py`; their content
is not retouched. The README arranges the same captures with rounded corners. Full captures and
run records remain in the lab's evidence archive.

App UI and artwork belong to the respective upstream projects and contributors; the source licenses
above do not relicense third-party content shown in the apps. The article comes from
[NASA Image of the Day](https://www.nasa.gov/feeds/iotd-feed/), specifically
[Heavyweight Stars at the Heart of the Carina Nebula](https://www.nasa.gov/image-detail/heavyweight-stars-at-the-heart-of-the-carina-nebula/).
Server descriptions and artwork were loaded from the servers by Ice Cubes. These examples imply no
endorsement by the apps, NASA, or Mastodon. No app binaries are distributed here.

## Second batch: variety and limits

The second batch adds a map renderer, encyclopedia, podcast browser, Markdown editor and game.
The rotating gallery contains six distinct apps, with two views of Ice Cubes. Its original feed/list
captures remain available in the evidence and picture collection.

- **Go Map!!** (`showcase-gomap-device-1`): open a coordinate URL around the Eiffel Tower,
  select the OpenStreetMap basemap, dismiss its imagery suggestion, pan, terminate and relaunch.
  The map opens again; this check does not claim that a forced termination preserves its viewport.
- **Wikipedia** (`showcase-wiki-device-2`): complete onboarding without an account, load Coral reef,
  save it, use its table of contents, relaunch, dismiss the seasonal prompts, and verify that the
  article is still saved. Load Earth for the published capture. No Wikipedia edits were made.
- **Pocket Casts** (`showcase-pocket-device-1`): complete onboarding without an account, search NASA,
  open and follow NASA ScienceCasts, browse its episodes, search Houston We Have a Podcast and load
  its artwork and description. Relaunch retains the followed show. No audio playback was tested.
- **FSNotes** (`showcase-notes-device-1`): dismiss its release notes, create a note, type several
  paragraphs, close and reopen the saved Markdown file. The sample text is lab-authored. The input
  tool used a different keyboard layout for `#`; the saved fixture's Markdown punctuation and list
  indentation were corrected before capture. The app code was unchanged. The native editor and separate web preview both render the note. The first preview capture was
  blank while loading; `rendered-settled.png` confirms the completed render in the attrapp device.
- **Previously tested, removed from the gallery: [2048](https://github.com/austinzheng/swift-2048/tree/169a0f84ee962d8a547cc0a8caeea1b4911c75ae)** (MIT, `showcase-2048-device-3`): the original app traps at
  `_UIApplicationEvaluateRuntimeIssueForNoSceneLifecycleAdoption`. A scene manifest alone prevents
  that trap but leaves a blank window. The accepted build adds a `UIWindowSceneDelegate` that creates
  a window and instantiates the original Main storyboard, with a matching scene configuration from
  the app delegate. The game itself is unchanged. Starting a game and swiping merges tiles and
  increases the score; relaunch returns to Start Game. This is not an unmodified-app result.

**Rejected sample:** [Authenticator](https://github.com/mattrubin/Authenticator/tree/0c6cdf41e06b52a25e349fe3f52ee304268cd72f)
(MIT, with original Apache-licensed portions) builds after workspace, deployment-target and signing
corrections, then fails iOS 27's scene-lifecycle check. It is not in the successful gallery.
No real authentication tokens were entered.

### Build setup for the second batch

All builds used Xcode 27.2, arm64, a generic iOS Simulator destination and a fresh derived-data
folder. Use the source revisions above. Source changes are confined to the stated 2048 adaptation.

| App | Project/workspace and scheme | Setup beyond the upstream defaults |
| --- | --- | --- |
| Go Map!! | `src/GoMap.xcodeproj`, `GoMap`, Debug | `CODE_SIGNING_ALLOWED=NO`. Keep the upstream deployment targets: a blanket iOS 15 override breaks its Live Activity extension. |
| Wikipedia | `Wikipedia.xcodeproj`, `Wikipedia`, Debug | Generate `Configurations/OpenSourceDebug.xcconfig` with empty `DEVELOPMENT_TEAM` and `SIGNING_DISAMBIGUATOR`. Use `CODE_SIGNING_ALLOWED=YES CODE_SIGN_IDENTITY=- DEVELOPMENT_TEAM=`. Disabling signing removes its app-group entitlement and causes a nil-container launch exception. |
| Pocket Casts | `podcasts.xcodeproj`, `Pocket Casts Staging`, StagingDebug | Use the documented `make external_contributor` empty credential template; no service credentials. `CI=1 CODE_SIGNING_ALLOWED=NO`. |
| FSNotes | `FSNotes.xcworkspace`, `FSNotes iOS`, Debug | `CODE_SIGNING_ALLOWED=NO`. |
| swift-2048 | `swift-2048.xcodeproj`, `swift-2048`, Debug | `IPHONEOS_DEPLOYMENT_TARGET=15.0 CODE_SIGNING_ALLOWED=NO`, plus the explicit scene adoption described above. |
| Authenticator | `Authenticator.xcworkspace`, `Authenticator`, Debug | Initialize recursive submodules; `IPHONEOS_DEPLOYMENT_TARGET=15.0 CODE_SIGNING_ALLOWED=YES CODE_SIGN_IDENTITY=- DEVELOPMENT_TEAM= OTHER_CODE_SIGN_FLAGS=--timestamp=none`. Its old SHA-1-only signing flag is rejected by this Xcode. These corrections do not fix its legacy lifecycle. |

### Additional captures and credits

| Tracked picture | Original capture | Content |
| --- | --- | --- |
| [Map](pictures/gomap-map.webp) | `showcase-gomap-device-1/paris.png` | OpenStreetMap tiles in Go Map!! |
| [Encyclopedia](pictures/wikipedia-article.webp) | `showcase-wiki-device-2/earth.png` | Earth in Wikipedia |
| [Podcasts](pictures/pocket-casts-podcast.webp) | `showcase-pocket-device-1/houston.png` | NASA's Houston We Have a Podcast in Pocket Casts |
| [Notes](pictures/fsnotes-editor.webp) | `showcase-notes-device-1/final-editor.png` | Lab-authored Markdown in FSNotes |

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL;
[standard map tiles](https://www.openstreetmap.org/copyright) are credited to OpenStreetMap.
Wikipedia's [Earth article](https://en.wikipedia.org/wiki/Earth) is by Wikipedia contributors,
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/); its lead photograph is
© **EUMETSAT**, [Meteosat-12, March equinox 2025](https://commons.wikimedia.org/wiki/File:Meteosat-12-fci-march-equinox-2025-noon.jpg),
used with source attribution under the permission documented on that file page. The app crops
its lead image; the capture is resized and WebP-encoded. The pictured podcast and cover art are
[NASA's Houston We Have a Podcast](https://www.nasa.gov/podcasts/houston-we-have-a-podcast/).
These examples imply no endorsement by the apps, OpenStreetMap, Wikimedia, EUMETSAT or NASA.

This batch does not test sync, accounts, publishing, purchases, navigation guidance, live location,
map uploads, podcast playback, secure-token storage, or the apps' XCTest suites. No new memory
benchmark was taken; the page's memory charts still come from the separate recorded measurements.

### Failure controls

`showcase-control-1` boots the same dedicated device in regular mode, preserving the app builds
and data. Afterwards it restores `empty` while shut down and leaves the device shut down.

- Authenticator still exits. UIKit explicitly logs that this SDK requires the UIScene lifecycle.
  The earlier unsigned build also lacked keychain entitlements (`-34018`); proper Xcode Simulator
  signing fixes that prerequisite, but not the lifecycle requirement.
- FSNotes renders the note in both modes. Its initial blank screenshot was a loading state;
  the saved `rendered-settled.png` from the attrapp run shows the web preview working.
- Pocket Casts automatically attempted two old NASA ScienceCasts downloads. Both initially showed
  “unknown error” in the attrapp run. One media URL also returns HTTP 403 to a host HEAD request.
  The other returns HTTP 200 and later completes after booting the same device in regular mode
  (`episodeStatus=5`, downloaded); the 403 item remains failed. This sequence does **not** isolate
  a daemon or prove a mode-specific defect: network timing, retry and the mode change are still
  confounded. Downloads and playback are excluded from its successful sample pending a repeat
  with a controlled media source.

A manually re-signed Authenticator diagnostic copy was rejected by Taskgated, then the lab's
home-screen process trapped while establishing keyboard focus for the app. It recovered when a
valid app launched. This separate focus/error-handling defect is retained for investigation; the
accepted samples use the existing home-screen process without a code change.
