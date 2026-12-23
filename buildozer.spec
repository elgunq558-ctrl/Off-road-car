[app]

# Tətbiqin adı və paket məlumatları
title = OFFROAD
package.name = offroad
package.domain = org.example.offroad

# Əsas faylın olduğu qovluq və daxil ediləcək genişlənmələr
source.dir = .
source.include_exts = py,png,jpg,jpeg,kv,atlas,ttf,wav,ogg,txt

# Versiya
version = 0.1

# Python asılılıqları (Pygame + Android SDL2 uyğunluğu üçün)
requirements = python3,pygame

# Ekran yönü (kodundakı LandscapeLeft LandscapeRight ilə uyğun)
orientation = landscape

# Tam ekran
fullscreen = 1

# Android API və arxitektura (Play Store üçün 64-bit vacibdir)
android.api = 33
android.minapi = 21
android.ndk = 25b
android.accept_sdk_license = True
android.archs = arm64-v8a

# İcazələr (yalnız lazım olan minimum)
android.permissions = INTERNET

# AAB yığımı üçün paket tipi
android.release_artifact = aab
android.debug_artifact = apk

# AAB-ni imzalamaq üçün keystore məlumatları (GitHub Secrets / env ilə də ötürə bilərsən)
# android.release_keystore = release.keystore
# android.release_keystore_passwd =
# android.release_keyalias = offroad
# android.release_keyalias_passwd =

[buildozer]

log_level = 2
warn_on_root = 1
