# Windows EXE 建置

使用 Python 3.12 x64 與 PyInstaller（建置時版本寫於發行說明）。先安裝 requirements-device.txt 與 pyinstaller，再安裝 requirements-ui.txt，於原始碼資料夾執行：

```powershell
python -m PyInstaller --noconfirm --clean --onedir --contents-directory "程式資料" --windowed --name "Pikmin launch" --add-data "web;web" --collect-all pymobiledevice3 --collect-all pytun_pmd3 --recursive-copy-metadata pymobiledevice3 --collect-all webview --collect-all pythonnet --collect-all clr_loader --hidden-import prepare_device start.py
```

整個 dist/Pikmin launch 資料夾必須一起散佈，不能只複製 EXE。依賴全部位於「程式資料」資料夾；發行 ZIP 不加外層資料夾，頂層只有 EXE 和此資料夾。說明和授權也放入「程式資料」。收藏預設儲存於 %LOCALAPPDATA%/YS-pikmin/data。--device-cli 是封裝的裝置工具入口，通道會用同一個 EXE 啟動，不需外部 Python。

桌面模式使用 WebView2，目標 Windows 需已安裝 Microsoft Edge WebView2 執行階段。EXE 不需外部 Python；Windows GUI 模式將診斷輸出寫到使用者資料夾 logs，而非程式資料夾。

## iOS 27 的 Wi-Fi 元件

使用獨立的 Python 3.12 環境，安裝 pymobiledevice3 11.67.1 與 PyInstaller 6.22.3。從原始碼資料夾建置：

```powershell
python -m pip install pymobiledevice3==11.67.1 PyInstaller==6.22.3
python -m PyInstaller --onedir --name "WiFi Service" --recursive-copy-metadata pymobiledevice3 --collect-all pytun_pmd3 --collect-submodules pmd_pytcp wifi_worker.py
```

將完整的 `WiFi Service` 輸出資料夾放入主程式旁的「程式資料」。啟動元件需使用主程式提供的私有管道，每台 iPhone 使用一個程序。主程式的 USB 與舊版 iOS 連線依賴仍維持 requirements-device.txt 指定的版本。
