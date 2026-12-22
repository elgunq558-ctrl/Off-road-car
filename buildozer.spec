[app]
title = Offroad Game
package.name = offroadgame
package.domain = com.elgunq.offroad
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,mp3,wav,obj,gltf
version = 0.1
requirements = python3,pygame
orientation = landscape
fullscreen = 1

[buildozer]
log_level = 2

[app:android]
android.archs = arm64-v8a
android.release_artifact = aab
