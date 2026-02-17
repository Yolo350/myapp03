[app]
title = 抖音续火花工具
package.name = sparkapp
package.domain = org.example
source.dir = .
source.include_exts = py,kv,png,jpg,jpeg,ttf,ttc
source.exclude_dirs = __pycache__,.git,build,dist
source.include_patterns = drawable-*/**,mipmap-*/**,android/**

version = 0.1.0

requirements = python3,kivy,pyjnius

orientation = portrait

fullscreen = 0

icon.filename = mipmap-xxxhdpi/ic_launcher.png
presplash.filename = drawable-xxxhdpi/splash.png

android.permissions = INTERNET,WAKE_LOCK,BIND_ACCESSIBILITY_SERVICE,ACCESSIBILITY_SERVICE,QUERY_ALL_PACKAGES
android.api = 33
android.minapi = 21
android.archs = arm64-v8a,armeabi-v7a

android.allow_backup = True
android.add_src = ./android/src
android.res_dir = ./android/res
android.extra_manifest = ./android/extra_manifest.xml

[buildozer]
log_level = 2
warn_on_root = 1
