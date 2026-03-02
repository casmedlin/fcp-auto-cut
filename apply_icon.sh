#!/bin/bash
cd /Users/casmedlin/Programing/fcp-auto-cut

if [ ! -f "icon.png" ]; then
    echo "❌ Error: Please save your image as 'icon.png' in this folder first."
    exit 1
fi

echo "Creating Apple Iconset..."
mkdir -p MyIcon.iconset

# Resize images for the iconset
sips -z 16 16     icon.png --out MyIcon.iconset/icon_16x16.png > /dev/null
sips -z 32 32     icon.png --out MyIcon.iconset/icon_16x16@2x.png > /dev/null
sips -z 32 32     icon.png --out MyIcon.iconset/icon_32x32.png > /dev/null
sips -z 64 64     icon.png --out MyIcon.iconset/icon_32x32@2x.png > /dev/null
sips -z 128 128   icon.png --out MyIcon.iconset/icon_128x128.png > /dev/null
sips -z 256 256   icon.png --out MyIcon.iconset/icon_128x128@2x.png > /dev/null
sips -z 256 256   icon.png --out MyIcon.iconset/icon_256x256.png > /dev/null
sips -z 512 512   icon.png --out MyIcon.iconset/icon_256x256@2x.png > /dev/null
sips -z 512 512   icon.png --out MyIcon.iconset/icon_512x512.png > /dev/null
sips -z 1024 1024 icon.png --out MyIcon.iconset/icon_512x512@2x.png > /dev/null

echo "Converting to .icns..."
iconutil -c icns MyIcon.iconset
rm -R MyIcon.iconset

echo "Applying icon to the App Bundle..."
cp MyIcon.icns "FCP Auto-Cut.app/Contents/Resources/AppIcon.icns"

# Update Info.plist to register the icon
/usr/libexec/PlistBuddy -c "Add :CFBundleIconFile string AppIcon" "FCP Auto-Cut.app/Contents/Info.plist" 2>/dev/null || /usr/libexec/PlistBuddy -c "Set :CFBundleIconFile AppIcon" "FCP Auto-Cut.app/Contents/Info.plist"

# Refresh the macOS icon cache so it shows up immediately
touch "FCP Auto-Cut.app"
xattr -cr "FCP Auto-Cut.app"

echo "✅ Success! The icon has been applied to 'FCP Auto-Cut.app'."
