name: Build AAB

on:
  push:
    branches: [ main ]
  workflow_dispatch:

jobs:
  build:
    runs-on: ubuntu-latest

    steps:
      - name: Layihəni götür
        uses: actions/checkout@v4

      - name: Python qur
        uses: actions/setup-python@v5
        with:
          python-version: '3.10'

      - name: Buildozer və lazımi alətləri yüklə
        run: |
          sudo apt update
          sudo apt install -y git zip unzip openjdk-17-jdk python3-pip autoconf libtool pkg-config zlib1g-dev libncurses5-dev libncursesw5-dev libtinfo6 cmake libffi-dev libssl-dev
          python3 -m pip install --upgrade pip --break-system-packages
          python3 -m pip install buildozer cython --break-system-packages

      - name: AAB faylını yığ
        run: buildozer -v android release

      - name: AAB faylını yükləmək üçün saxla
        uses: actions/upload-artifact@v4
        with:
          name: offroad-aab
          path: bin/*.aab
