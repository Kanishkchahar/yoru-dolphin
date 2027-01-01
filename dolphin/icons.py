"""Build Dolphin's Qt resources and the matching Yoru Line desktop artwork."""

import argparse
from pathlib import Path

ACTIONS = {
    "go-previous-symbolic": "M14.5 5.5 8 12l6.5 6.5",
    "go-next-symbolic": "M9.5 5.5 16 12l-6.5 6.5",
    "go-up": "M5.5 15 12 8.5l6.5 6.5",
    "view-list-icons-symbolic": "M4 4h6v6H4ZM14 4h6v6h-6ZM4 14h6v6H4ZM14 14h6v6h-6Z",
    "view-list-details-symbolic": "M4 5h4v4H4ZM4 15h4v4H4ZM12 7h8M12 17h8",
    "view-split-left-right": "M5 4h14q2 0 2 2v12q0 2-2 2H5q-2 0-2-2V6q0-2 2-2ZM12 4v16",
    "system-search-symbolic": "M17 10.5a6.5 6.5 0 1 1-13 0 6.5 6.5 0 1 1 13 0ZM15 15l5.5 5.5",
    "open-menu-symbolic": "M5 6h14M5 12h14M5 18h14",
}

BADGES = {
    "yoru-python": "M6 6h5q4 0 4 4t-4 4H6m0-8v12m9-3 2 3 3-6m-3 6-2 2",
    "yoru-node": "M6 17V7l8 10V7M18 7v7q0 3-2 3",
    "yoru-docker": "M4 12h16q-1 6-9 6-5 0-7-6ZM7 9h1m3 0h1m3 0h1m-5-3h1",
    "yoru-terraform": "M5 6l6 3v5l-6-3ZM13 9l6-3v5l-6 3Zm-2 7 6-3v5l-6 3Z",
    "yoru-modified": "M6 18l1-4L16 5l3 3-9 9ZM14 7l3 3",
    "yoru-staged": "M5 12l5 5 9-10",
    "yoru-untracked": "M8 9a4 4 0 1 1 6 3.5q-2 1-2 2.5M12 18v.3",
    "yoru-conflict": "M12 6v8m0 4v.2",
    "yoru-source": "M8 8l-4 4 4 4m8-8 4 4-4 4M13.5 6l-3 12",
    "yoru-branch": "M8 9v6M8 14c0-3 8 0 8-5M10 7a2 2 0 1 0-4 0 2 2 0 1 0 4 0M18 7a2 2 0 1 0-4 0 2 2 0 1 0 4 0M10 17a2 2 0 1 0-4 0 2 2 0 1 0 4 0",
    "yoru-build": "M5 18l9-9M8 8l3-3h2l6 6-3 3-6-6ZM5 18l1 1 9-9",
    "yoru-modules": "M12 5l6 3.5v7L12 19l-6-3.5v-7ZM6 8.5l6 3.5 6-3.5M12 12v7",
}

BADGE_COLORS = {
    "yoru-modified": ("#694321", "#ffcf94"),
    "yoru-staged": ("#22584e", "#a6ecce"),
    "yoru-untracked": ("#345374", "#a9daff"),
    "yoru-conflict": ("#842e54", "#ffbed4"),
}

# Each path uses a 24-unit canvas, also used for small Places icons.
FOLDERS = {
    "folder folder-blue inode-directory": "M3 7a2 2 0 0 1 2-2h5l2 2h7a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2Z",
    "user-home": "M4 10l8-7 8 7v9a1 1 0 0 1-1 1h-5v-6h-4v6H5a1 1 0 0 1-1-1Z",
    "desktop folder-desktop user-desktop": "M5 4h14q2 0 2 2v9q0 2-2 2H5q-2 0-2-2V6q0-2 2-2ZM12 17v3m-4 0h8",
    "folder-documents": "M7 3h7l5 5v11q0 2-2 2H7q-2 0-2-2V5q0-2 2-2ZM14 3v5h5M9 12h6m-6 4h4",
    "folder-download folder-downloads": "M12 3v12m-5-5 5 5 5-5M4 16v2q0 2 2 2h12q2 0 2-2v-2",
    "folder-image folder-images folder-picture folder-pictures": (
        "M6 4h12q3 0 3 3v10q0 3-3 3H6q-3 0-3-3V7q0-3 3-3Z"
        "M3 16l5-5 6 6m-2-2 4-4 5 5M14 8a.85.85 0 1 0 0 .01Z"
    ),
    "folder-video folder-videos": "M6 4h12q3 0 3 3v10q0 3-3 3H6q-3 0-3-3V7q0-3 3-3ZM10 9l5 3-5 3Z",
    "folder-music": "M9 17V6l11-2v11M9 17a3 3 0 1 1-6 0 3 3 0 1 1 6 0ZM20 15a3 3 0 1 1-6 0 3 3 0 1 1 6 0Z",
    "folder-public folder-publicshare": "M3 12a9 9 0 1 0 18 0 9 9 0 1 0-18 0ZM3 12h18M12 3c-5 4-5 14 0 18 5-4 5-14 0-18Z",
    "folder-templates": "M4 4h6v6H4ZM14 4h6v6h-6ZM4 14h6v6H4ZM17 14v6m-3-3h6",
    "folder-recent folder-temp": "M3 12a9 9 0 1 0 18 0 9 9 0 1 0-18 0ZM12 7v5l3 2",
    "favorites folder-favorites": "M12 2.5l3 6 6.5 1-4.75 4.65 1.15 6.6L12 17.6l-5.9 3.15 1.15-6.6L2.5 9.5l6.5-1Z",
    "folder-network": ("M9 3h6v5H9ZM3 16h6v5H3Zm12 0h6v5h-6Z"
                       "M12 8v4M6 16v-4h12v4"),
    "folder-locked": ("M7 10h10q2 0 2 2v7q0 2-2 2H7q-2 0-2-2v-7q0-2 2-2Z"
                      "M8 10V7a4 4 0 0 1 8 0v3M12 14v3"),
}

# Back gradient, front gradient, rim and paper. Small sidebar symbols stay monochrome.
LAVENDER = ("#9d90d8", "#595188", "#c6b6fa", "#a698e2", "#8176c5", "#e3d8ff", "#eeeaff")
FOLDER_COLORS = {
    "folder-download": ("#70baa9", "#3a746f", "#a6ebcf", "#72c4af", "#4b9896", "#d4fff0", "#e4fff6"),
    "folder-documents": ("#7ba7df", "#445e98", "#b2d8ff", "#86b4ee", "#6085cc", "#dbecff", "#eaf5ff"),
    "folder-image": ("#d88ca8", "#8a4c76", "#ffc0d1", "#e69cb7", "#bd709b", "#ffe0e7", "#fff0f6"),
}


def folder_cover(colors, emblem):
    back, base, top, middle, bottom, rim, paper = colors
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128" fill="none">
  <defs>
    <linearGradient id="back" x2="0" y2="1">
      <stop stop-color="{back}"/><stop offset="1" stop-color="{base}"/>
    </linearGradient>
    <linearGradient id="front" x1=".25" y1="0" x2=".55" y2="1">
      <stop stop-color="{top}"/><stop offset=".33" stop-color="{middle}"/>
      <stop offset="1" stop-color="{bottom}"/>
    </linearGradient>
    <linearGradient id="rim" x2="0" y2="1">
      <stop stop-color="{rim}"/><stop offset=".6" stop-color="{top}" stop-opacity=".1"/>
    </linearGradient>
  </defs>
  <path fill="url(#back)" d="M15 32q0-12 12-12h20c9 0 10 9 19 9h35q12 0 12 12v44H15Z"/>
  <rect x="21" y="35" width="86" height="41" rx="6" fill="{paper}"/>
  <path fill="url(#front)" stroke="url(#rim)" stroke-width="1.1"
        d="M12 58q0-12 12-12h29c10 0 10-7 20-7h31q12 0 12 12v46q0 12-12 12H24q-12 0-12-12Z"/>
{emblem}</svg>
"""


def trash(full):
    # Raise the lid and expose two sheets when Trash contains files.
    tilt = 'translate(-4 -4) rotate(-13 25 37)' if full else ''
    sheets = '''  <path fill="#ddceff" d="M38 29l42-10 9 41H46Z"/>
  <path fill="#fff4fb" d="M56 20l39 8-8 35H47Z"/>
''' if full else ''
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
  <defs>
    <linearGradient id="bin" x1=".2" y1="0" x2=".6" y2="1">
      <stop stop-color="#c6b6fa"/><stop offset="1" stop-color="#8176c5"/>
    </linearGradient>
  </defs>
  <path fill="#5e538f" d="M26 36h76l-3 22H29Z"/>
{sheets}  <path fill="url(#bin)" d="M27 44h74l-6 59q-1 10-12 10H45q-11 0-12-10Z"/>
  <path d="M48 60l3 36M64 60v36M80 60l-3 36" fill="none" stroke="#f1eaff"
        stroke-width="5" stroke-linecap="round"/>
  <g transform="{tilt or 'translate(0 0)'}">
    <path d="M49 32v-6q0-6 6-6h18q6 0 6 6v6" fill="none" stroke="#c7b7fa" stroke-width="7"/>
    <rect x="20" y="30" width="88" height="11" rx="5.5" fill="#e7deff"/>
  </g>
</svg>
"""

# Use paths for the labels so the icons render without a particular font.
# Each glyph occupies an 8 by 12 unit cell.
GLYPHS = {
    "A": "M0 12 4 0l4 12M1.5 8h5",
    "B": "M0 0v12h4q4 0 4-3T4 6H0h4q3.5 0 3.5-3T4 0Z",
    "C": "M8 2Q7 0 4.5 0 0 0 0 6t4.5 6Q7 12 8 10",
    "D": "M0 0v12h3q5 0 5-6T3 0Z",
    "E": "M8 0H0v12h8M0 6h6",
    "F": "M8 0H0v12M0 6h6",
    "G": "M8 2Q7 0 4.5 0 0 0 0 6t4.5 6Q7 12 8 11V7H5",
    "H": "M0 0v12M8 0v12M0 6h8",
    "I": "M1 0h6M4 0v12M1 12h6",
    "J": "M2 0h6M7 0v8q0 4-3.5 4T0 9",
    "K": "M0 0v12M8 0 0 7m3-2 5 7",
    "L": "M0 0v12h8",
    "M": "M0 12V0l4 7 4-7v12",
    "N": "M0 12V0l8 12V0",
    "O": "M4 0Q0 0 0 6t4 6 4-6-4-6Z",
    "P": "M0 12V0h4q4 0 4 3.5T4 7H0",
    "Q": "M4 0Q0 0 0 6t4 6 4-6-4-6ZM5 9l4 4",
    "R": "M0 12V0h4q4 0 4 3.5T4 7H0m4 0 4 5",
    "S": "M7.5 1Q6 0 4 0 0 0 0 3t4 3 4 3-4 3Q2 12 0 11",
    "T": "M0 0h8M4 0v12",
    "U": "M0 0v8q0 4 4 4t4-4V0",
    "V": "M0 0l4 12L8 0",
    "W": "M0 0l1 12 3-7 3 7L8 0",
    "X": "M0 0l8 12M8 0 0 12",
    "Y": "M0 0l4 6 4-6M4 6v6",
    "Z": "M0 0h8L0 12h8",
    "1": "M1 3l4-3v12M1 12h7",
    "2": "M0 3Q1 0 4 0q4 0 4 3T0 12h8",
    "3": "M0 1Q2 0 4 0q4 0 4 3T4 6H3h1q4 0 4 3t-4 3q-2 0-4-1",
    "4": "M6 12V0L0 8h8",
    "7": "M0 0h8L2 12",
    "+": "M0 6h8M4 2v8",
    "#": "M3 0 1 12M7 0 5 12M0 4h8M0 8h8",
}

# Paper, accent and ink. Keep the label legible against its pale backing.
PALETTES = {
    "mint": ("#daf4f0", "#92cec8", "#245454"),
    "iris": ("#e2e6ff", "#a0acf4", "#393a83"),
    "rose": ("#ffe3ed", "#ec9fb7", "#822f55"),
    "peach": ("#ffebd8", "#efa982", "#823f28"),
    "sage": ("#e6f6dc", "#a1d598", "#2d5938"),
    "lilac": ("#f3e4ff", "#c6a1eb", "#593782"),
    "honey": ("#fff4d2", "#ebc079", "#744914"),
    "sky": ("#def1ff", "#91c5ef", "#22537c"),
    "slate": ("#e3e8f7", "#a1accb", "#344266"),
}

# Marks on the top half of each page, above the format label.
MARKS = {
    "lines": "M40 36h21M40 48h47M40 60h33",
    "code": "M51 43l-9 8 9 8m26-16 9 8-9 8M68 38l-8 26",
    "terminal": "M44 40l11 11-11 11M63 62h19",
    "package": "M64 36l16 8v15l-16 8-16-8V44ZM48 44l16 8 16-8M64 52v15M56 40l16 8",
    "key": "M62 51a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM62 51h22m-4 0v8m-9-8v5",
    "archive": "M58 30h6m0 6h6m-12 6h6m0 6h6M59 54h10l2 10H57Z",
    "table": "M44 40h40v24H44ZM44 48h40M44 56h40M57 40v24M71 40v24",
    "chart": "M48 61V49m11 12V39m11 22V54m11 7V45",
    "photo": "M43 62l13-16 12 14 8-8 10 10ZM73 42a2 2 0 1 0 0 .1Z",
    "audio": "M43 49v5m10-12v19m11-26v32m11-25v19m10-12v5",
    "settings": "M44 44h7m10 0h23M44 59h23m10 0h7M51 44a5 5 0 1 0 10 0 5 5 0 1 0-10 0M67 59a5 5 0 1 0 10 0 5 5 0 1 0-10 0",
    "font": "M44 62l9-24 9 24M47 55h12M83 49v13m0-6.5a6.5 6.5 0 1 0-13 0 6.5 6.5 0 1 0 13 0",
}

# Qt selects icons by MIME name. Keep aliases together and avoid overriding
# generic binary or text fallbacks with a specific extension.
FORMATS = {
    "lines": {
        "TXT": ("mint", "text-plain"),
        "PDF": ("rose", "application-pdf viewpdf"),
        "PS": ("rose", "application-postscript"),
        "SRT": ("lilac", "application-x-srt"),
        "DOT": ("iris", "application-msword-template"),
        "DOCX": ("iris", "application-vnd.openxmlformats-officedocument.wordprocessingml.document"),
        "DOC": ("iris", "application-msword"),
        "ODT": ("sky", "application-vnd.oasis.opendocument.text"),
        "RTF": ("mint", "application-rtf text-rtf"),
        "MD": ("sky", "text-markdown text-x-markdown"),
        "LOG": ("slate", "text-x-log"),
        "EPUB": ("lilac", "application-epub+zip"),
        "TEX": ("mint", "text-x-tex"),
        "RST": ("sky", "text-x-rst"),
        "INFO": ("mint", "text-x-texinfo text-x-authors"),
        "TEXT": ("mint", "text-x-generic"),
    },
    "code": {
        "PY": ("peach", "text-x-python text-x-python2 text-x-python3 application-x-python"),
        "PYC": ("peach", "application-x-python-bytecode"),
        "XML": ("lilac", "application-xml text-xml"),
        "HTML": ("peach", "text-html application-xhtml+xml viewhtml"),
        "SGML": ("lilac", "text-sgml"),
        "WML": ("lilac", "text-vnd.wap.wml"),
        "RDF": ("lilac", "text-rdf+xml"),
        "XSD": ("lilac", "application-xsd"),
        "XSL": ("lilac", "application-xslt+xml text-x-xslfo"),
        "DTD": ("slate", "text-x-dtd"),
        "KML": ("sage", "application-vnd.google-earth.kml+xml"),
        "HS": ("iris", "text-x-haskell"),
        "PAS": ("sky", "text-x-pascal"),
        "R": ("sky", "text-x-r"),
        "SCALA": ("rose", "text-x-scala"),
        "TCL": ("peach", "text-x-tcl"),
        "CSS": ("sky", "text-css"),
        "SCSS": ("rose", "text-x-scss"),
        "JS": ("honey", "text-javascript application-javascript application-x-javascript"),
        "TS": ("sky", "application-typescript text-typescript text-x-typescript"),
        "JAVA": ("peach", "text-x-java text-x-java-source application-x-java application-x-java-applet"),
        "KT": ("lilac", "text-x-kotlin"),
        "C": ("sky", "text-x-csrc"),
        "C++": ("iris", "text-x-c++src"),
        "H": ("sky", "text-x-chdr"),
        "HPP": ("iris", "text-x-c++hdr"),
        "C#": ("lilac", "text-x-csharp"),
        "GO": ("mint", "text-x-go"),
        "RS": ("peach", "text-rust text-x-rust"),
        "DART": ("sky", "application-vnd.dart"),
        "PHP": ("iris", "application-x-php"),
        "RB": ("rose", "application-x-ruby"),
        "LUA": ("iris", "text-x-lua"),
        "QML": ("mint", "text-x-qml"),
        "SQL": ("sky", "application-sql text-x-sql"),
        "PL": ("iris", "application-x-perl"),
        "IPYNB": ("peach", "application-x-ipynb+json"),
    },
    "terminal": {
        "SH": ("slate", "text-x-shellscript application-x-shellscript"),
        "PS1": ("sky", "application-x-powershell"),
        "BAT": ("slate", "application-x-bat text-x-msdos-batch"),
        "FISH": ("mint", "application-x-fishscript"),
        "MAKE": ("sage", "text-x-makefile"),
        "CMAKE": ("iris", "text-x-cmake"),
        "GRADLE": ("mint", "text-x-gradle"),
        "DOCKER": ("sky", "text-x-dockerfile text-dockerfile"),
        "SCRIPT": ("slate", "text-x-script application-x-executable-script"),
        "RUN": ("iris", "application-x-executable application-x-executable-1"),
    },
    "settings": {
        "JSON": ("honey", "application-json application-json5"),
        "YAML": ("mint", "application-yaml application-x-yaml text-yaml text-x-yaml"),
        "TOML": ("peach", "application-toml"),
        "INI": ("slate", "text-x-ini"),
        "DIFF": ("sage", "text-x-patch"),
        "THEME": ("lilac", "application-x-theme"),
        "LNK": ("sky", "application-x-ms-shortcut"),
        "SMB": ("mint", "application-x-smb-server"),
        "TOR": ("sage", "application-x-bittorrent"),
    },
    "key": {
        "P12": ("rose", "application-pkcs12 application-x-pkcs12 application-pkcs12+pem"),
        "CERT": ("lilac", "application-pkix-cert application-pkix-cert+pem application-x-x509-ca-cert"),
    },
    "package": {
        "APK": ("sage", "application-vnd.android.package-archive android-package-archive"),
        "AAB": ("sage", "application-vnd.android.app-bundle"),
        "JAR": ("peach", "application-java-archive application-x-java-archive"),
        "DEB": ("rose", "application-vnd.debian.binary-package application-x-deb"),
        "RPM": ("sky", "application-x-rpm application-x-source-rpm"),
        "ISO": ("iris", "application-x-cd-image application-vnd.efi.iso application-x-iso application-x-compressed-iso"),
        "DISK": ("slate", "application-x-qemu-disk"),
        "PKG": ("lilac", "package-x-generic application-x-xz-pkg"),
        "EXE": ("sky", "application-x-ms-dos-executable application-x-msdownload"),
        "MSI": ("iris", "application-x-msi"),
        "APP": ("lilac", "application-vnd.appimage application-x-iso9660-appimage"),
        "FLAT": ("sky", "application-vnd.flatpak application-vnd.flatpak.ref"),
    },
    "archive": {
        "ZIP": ("honey", "application-zip"),
        "7Z": ("lilac", "application-x-7z-compressed"),
        "RAR": ("peach", "application-vnd.rar application-x-rar application-x-rar-compressed"),
        "TAR": ("honey", "application-x-tar application-x-tarz application-x-compressed-tar application-x-xz-compressed-tar "
                         "application-x-bzip2-compressed-tar application-x-bzip-compressed-tar application-x-zstd-compressed-tar"),
        "GZ": ("mint", "application-gzip application-x-gzip"),
        "BZ": ("honey", "application-x-bzip2 application-x-bzip"),
        "XZ": ("sky", "application-x-xz"),
        "ZST": ("lilac", "application-zstd"),
        "PAK": ("lilac", "application-x-pak"),
        "ARC": ("honey", "application-x-archive application-x-compress"),
    },
    "table": {
        "CSV": ("sage", "text-csv"),
        "TSV": ("mint", "text-tab-separated-values"),
        "XLS": ("sage", "application-vnd.ms-excel"),
        "XLSX": ("sage", "application-vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
        "ODS": ("mint", "application-vnd.oasis.opendocument.spreadsheet"),
        "DB": ("sky", "application-vnd.sqlite3 application-x-sqlite3 application-x-sqlite2 "
                      "application-x-kexiproject-sqlite application-x-kexiproject-sqlite2 application-x-kexiproject-sqlite3"),
        "ODB": ("mint", "application-vnd.oasis.opendocument.database"),
        "XLSB": ("sage", "application-vnd.ms-excel.sheet.binary.macroenabled.12"),
        "XLSM": ("sage", "application-vnd.ms-excel.sheet.macroenabled.12"),
        "XLTM": ("sage", "application-vnd.ms-excel.template.macroenabled.12"),
        "XLAM": ("sage", "application-vnd.ms-excel.addin.macroenabled.12"),
    },
    "chart": {
        "PPT": ("peach", "application-vnd.ms-powerpoint"),
        "PPTX": ("peach", "application-vnd.openxmlformats-officedocument.presentationml.presentation application-vnd.ms-powerpoint.12"),
        "PPTM": ("peach", "application-vnd.ms-powerpoint.presentation.macroenabled.12"),
        "PPSM": ("peach", "application-vnd.ms-powerpoint.slideshow.macroenabled.12"),
        "POTM": ("peach", "application-vnd.ms-powerpoint.template.macroenabled.12"),
        "PPAM": ("peach", "application-vnd.ms-powerpoint.addin.macroenabled.12"),
        "SLDM": ("peach", "application-vnd.ms-powerpoint.slide.macroenabled.12"),
        "ODP": ("honey", "application-vnd.oasis.opendocument.presentation"),
    },
    "photo": {
        "PNG": ("sky", "image-png"),
        "JPG": ("rose", "image-jpeg"),
        "GIF": ("lilac", "image-gif"),
        "SVG": ("honey", "image-svg+xml image-svg+xml-compressed"),
        "WEBP": ("mint", "image-webp"),
        "AVIF": ("iris", "image-avif"),
        "HEIF": ("mint", "image-heif image-heic"),
        "BMP": ("sky", "image-bmp"),
        "TIFF": ("peach", "image-tiff"),
        "PSD": ("iris", "image-vnd.adobe.photoshop image-x-psd"),
        "JXL": ("sky", "image-jxl"),
        "ICO": ("mint", "image-vnd.microsoft.icon image-x-icon"),
        "AI": ("honey", "application-illustrator"),
        "BLEND": ("peach", "application-x-blender"),
    },
    "audio": {
        "MP3": ("rose", "audio-mpeg audio-mp3 audio-x-mp3 audio-x-mpeg"),
        "MP2": ("rose", "audio-mp2 audio-x-mp2"),
        "CDA": ("iris", "application-x-cda"),
        "ADPCM": ("mint", "audio-x-adpcm"),
        "M4A": ("lilac", "audio-mp4"),
        "WAV": ("mint", "audio-vnd.wave audio-wav audio-x-wav"),
        "FLAC": ("sky", "audio-flac audio-x-flac"),
        "OGG": ("peach", "audio-ogg"),
    },
    "font": {
        "TTF": ("rose", "font-ttf application-x-font-ttf"),
        "OTF": ("lilac", "font-otf application-x-font-otf"),
        "WOFF": ("mint", "font-woff font-woff2"),
    },
}


def document(mark, label, palette):
    paper, accent, ink = PALETTES[palette]
    width = 8 + (len(label) - 1) * 13
    scale = min(1, 49 / width)
    letters = "".join(f'<path transform="translate({i * 13} 0)" d="{GLYPHS[char]}"/>'
                      for i, char in enumerate(label))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128">
  <defs>
    <linearGradient id="page" x1=".2" y1="0" x2=".45" y2="1">
      <stop stop-color="{paper}"/><stop offset="1" stop-color="{accent}"/>
    </linearGradient>
  </defs>
  <path fill="url(#page)" d="M24 24q0-12 12-12h38q4 0 7 3l20 20q3 3 3 7v62q0 12-12 12H36q-12 0-12-12Z"/>
  <path fill="{ink}" opacity=".2" d="M77 13v20q0 9 9 9h18v-2Z"/>
  <path fill="#fff" opacity=".7" d="M77 12.5V31q0 8 8 8h18.5q-.5-2-2.5-4L81 15q-2-2-4-2.5Z"/>
  <path d="{MARKS[mark]}" fill="none" stroke="{ink}" stroke-opacity=".62"
        stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>
  <rect x="34" y="74" width="60" height="28" rx="8" fill="#fff" fill-opacity=".6"/>
  <g transform="translate(64 88) scale({scale}) translate({-width / 2} -6)"
     fill="none" stroke="{ink}" stroke-width="2.65" stroke-linecap="round" stroke-linejoin="round">{letters}</g>
</svg>
"""


VIDEO_TYPES = (
    "video-x-generic", "video-mp4", "video-x-m4v", "video-matroska", "video-x-matroska",
    "video-quicktime", "video-webm", "video-mpeg", "video-ogg", "video-vnd.avi",
    "video-x-msvideo", "video-x-ms-wmv", "video-x-flv", "video-mp2t", "video-3gpp",
)

VIDEO = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
  <defs>
    <linearGradient id="film" x1=".25" y1="0" x2=".6" y2="1">
      <stop stop-color="#b4a8ef"/><stop offset="1" stop-color="#7165b8"/>
    </linearGradient>
  </defs>
  <rect x="12" y="22" width="104" height="84" rx="14" fill="url(#film)"/>
  <rect x="12.6" y="22.6" width="102.8" height="82.8" rx="13.4" fill="none"
        stroke="#e3d8ff" stroke-opacity=".55" stroke-width="1.2"/>
  <path d="M28 32h72M28 96h72" fill="none" stroke="#f2eeff" stroke-opacity=".8"
        stroke-width="4" stroke-linecap="round" stroke-dasharray="4 9.6"/>
  <circle cx="64" cy="64" r="22" fill="#6251a0" fill-opacity=".38" stroke="#f3efff" stroke-width="3"/>
  <path d="M59 54q-2-1-2 2v16q0 3 2 2l16-9q2-1 0-2Z" fill="#faf8ff"/>
</svg>
"""

INFORMATION = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
  <defs>
    <linearGradient id="iris" x1=".25" y1="0" x2=".6" y2="1">
      <stop stop-color="#c6b6fa"/><stop offset="1" stop-color="#8176c5"/>
    </linearGradient>
  </defs>
  <circle cx="64" cy="64" r="43" fill="url(#iris)"/>
  <circle cx="64" cy="44" r="5" fill="#faf8ff"/>
  <path d="M58 60h6v25m-7 0h14" fill="none" stroke="#faf8ff" stroke-width="7"
        stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""

INDEX = """[Icon Theme]
Name=Yoru Dolphin
Inherits=Yoru-Line,breeze,hicolor
Hidden=true
Directories=24x24/actions,24x24/places,64x64/places,64x64/mimetypes,64x64/status

[64x64/status]
Context=Status
Type=Scalable
Size=64
MinSize=16
MaxSize=512

[64x64/mimetypes]
Context=MimeTypes
Type=Scalable
Size=64
MinSize=8
MaxSize=512

[24x24/actions]
Context=Actions
Type=Scalable
Size=24
MinSize=8
MaxSize=64

[24x24/places]
Context=Places
Type=Scalable
Size=24
MinSize=8
MaxSize=24

[64x64/places]
Context=Places
Type=Scalable
Size=64
MinSize=32
MaxSize=512
"""


def symbol(path, *, place=False):
    # Leave space before the label without changing KDE's row or click targets.
    box, stroke = ("0 -2 28 28", 1.7) if place else ("0 0 24 24", 1.45)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="{box}" '
            f'fill="none" stroke="#cec6e7" stroke-width="{stroke}" stroke-linejoin="round" '
            f'stroke-linecap="round"><path d="{path}"/></svg>')


def large_icons():
    """Shared, scalable assets for both themes."""
    for mark, formats in FORMATS.items():
        for label, (palette, names) in formats.items():
            page = document(mark, label, palette)
            for name in names.split():
                yield f"mimetypes/{name}.svg", page
    for name in VIDEO_TYPES:
        yield f"mimetypes/{name}.svg", VIDEO
    for group, path in FOLDERS.items():
        stroke = f'<path stroke-linejoin="round" stroke-linecap="round" d="{path}"/>'
        emblem = ('  <g transform="translate(40 51) scale(2)" stroke="#faf8ff" '
                  f'stroke-width="1.65">{stroke}</g>\n')
        names = group.split()
        colors = FOLDER_COLORS.get(names[0], LAVENDER)
        cover = folder_cover(colors, "" if "folder" in names else emblem)
        for name in names:
            yield f"places/{name}.svg", cover
    # Standard KDE color names still resolve in Breeze outside Dolphin.
    for name, colors in {
        "violet": LAVENDER, "green": FOLDER_COLORS["folder-download"],
        "cyan": FOLDER_COLORS["folder-documents"], "red": FOLDER_COLORS["folder-image"],
        "orange": ("#eea485", "#995e54", "#ffd1b1", "#f4b793", "#cf836d", "#ffe4cf", "#fff0e7"),
        "yellow": ("#deb569", "#896d3a", "#ffe5a4", "#e9c784", "#c39f53", "#fff0c5", "#fff5db"),
    }.items():
        yield f"places/folder-{name}.svg", folder_cover(colors, "")
    yield "places/user-trash.svg", trash(False)
    yield "places/user-trash-full.svg", trash(True)


def desktop_icons(theme):
    # The system theme also supplies fallbacks for unknown types.
    large = theme / "64x64"
    for name, contents in large_icons():
        (large / name).write_text(contents, encoding="utf-8")
    for name in ("application-octet-stream", "none", "unknown", "application-x-zerosize"):
        page = document("lines", "FILE", "slate")
        (large / "mimetypes" / f"{name}.svg").write_text(page, encoding="utf-8")


def generate(output):
    entries = []

    def add(name, contents):
        file = output / "Yoru-Dolphin" / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(contents, encoding="utf-8")
        entries.append(f"<file>Yoru-Dolphin/{name}</file>\n")

    add("index.theme", INDEX)
    add("64x64/status/dialog-information.svg", INFORMATION)
    for name, path in BADGES.items():
        fill, border = BADGE_COLORS.get(name, ("#514576", "#ad9cdb"))
        badge = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="-2 -2 28 28" width="28" height="28">'
                 f'<rect x=".5" y=".5" width="23" height="23" rx="8" fill="{fill}" stroke="{border}"/>'
                 f'<path d="{path}" fill="none" stroke="#f1eaff" stroke-width="1.7" '
                 'stroke-linecap="round" stroke-linejoin="round"/></svg>')
        add(f"64x64/status/{name}.svg", badge)
    for name, contents in large_icons():
        add(f"64x64/{name}", contents)
    for name, path in ACTIONS.items():
        add(f"24x24/actions/{name}.svg", symbol(path))
    for group, path in FOLDERS.items():
        for name in group.split():
            add(f"24x24/places/{name}.svg", symbol(path, place=True))
    (output / "icons.qrc").write_text(f'<RCC><qresource prefix="/icons">{"".join(entries)}</qresource></RCC>')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--desktop", action="store_true", help="sync an existing Yoru Line theme directory")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.desktop:
        desktop_icons(args.output)
    else:
        generate(args.output)
