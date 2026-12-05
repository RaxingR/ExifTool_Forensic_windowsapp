"""Turns ExifTool JSON output into structured, categorised entries."""
from __future__ import annotations

import json
import re
from typing import Any

from core.models import MetadataEntry, MetadataResult

# Structural categories (each entry belongs to exactly one).
STRUCTURAL_ORDER = [
    "File System", "EXIF", "GPS", "IPTC", "XMP", "MakerNotes", "ICC Profile",
    "Composite", "Format-Specific", "ExifTool",
]
# Topic filters (an entry may match one or more).
TOPIC_CATEGORIES = ["Camera Information", "Image Information", "Software Information"]
ALL_CATEGORIES = STRUCTURAL_ORDER + TOPIC_CATEGORIES

_MAKER_GROUPS = {
    "canon", "nikon", "sony", "olympus", "pentax", "panasonic", "fujifilm", "samsung", "apple",
    "minolta", "ricoh", "casio", "sigma", "leica", "kodak", "ge", "hp", "jvc", "sanyo", "dji",
    "gopro", "google", "makernotes", "phaseone", "sanyo", "motorola", "huawei", "xiaomi",
}
_EXIF_GROUPS = {"ifd0", "ifd1", "exififd", "subifd", "interopifd", "gps", "thumbnailifd", "ifd2"}

IMAGE_INFO_NAMES = {n.lower() for n in [
    "FileType", "FileTypeExtension", "MIMEType", "ImageWidth", "ImageHeight", "ImageSize",
    "Megapixels", "ExifImageWidth", "ExifImageHeight", "BitsPerSample", "BitDepth", "ColorComponents",
    "ColorSpace", "Orientation", "Compression", "XResolution", "YResolution", "ResolutionUnit",
    "YCbCrSubSampling", "EncodingProcess", "ExifByteOrder", "PhotometricInterpretation", "ColorType",
    "Interlace", "SamplesPerPixel", "ProfileDescription", "ProfileClass", "ColorSpaceData",
    "PixelsPerUnitX", "PixelsPerUnitY", "Gamma", "ImageDescription", "ComponentsConfiguration",
]}
CAMERA_NAMES = {n.lower() for n in [
    "Make", "Model", "LensMake", "LensModel", "LensID", "LensInfo", "Lens", "LensSerialNumber",
    "SerialNumber", "BodySerialNumber", "InternalSerialNumber", "CameraSerialNumber", "FirmwareVersion",
    "OwnerName", "CameraOwnerName", "ExposureTime", "ShutterSpeed", "ShutterSpeedValue", "FNumber",
    "Aperture", "ApertureValue", "MaxApertureValue", "ISO", "FocalLength", "FocalLengthIn35mmFormat",
    "Flash", "ExposureProgram", "MeteringMode", "WhiteBalance", "ExposureCompensation", "ExposureMode",
    "SceneCaptureType", "DigitalZoomRatio", "SensingMethod", "LightSource", "BrightnessValue",
    "SubjectDistance", "ImageUniqueID", "ShutterCount", "CircleOfConfusion", "FieldOfView",
    "HyperfocalDistance", "ScaleFactor35efl", "LightValue", "DeviceModel", "CameraModelName",
]}
SOFTWARE_NAMES = {n.lower() for n in [
    "Software", "CreatorTool", "HistorySoftwareAgent", "ProcessingSoftware", "HostComputer", "Producer",
    "Creator", "Application", "Encoder", "EncodedBy", "WritingApplication", "HistoryAction",
    "HistoryChanged", "HistoryParameters", "HistoryWhen", "HistoryInstanceID", "DerivedFromDocumentID",
    "DocumentID", "OriginalDocumentID", "InstanceID", "PDFVersion", "Format", "AppVersion",
]}

_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def format_value(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "True" if value else "False"
    if isinstance(value, str):
        text = value
    elif isinstance(value, (int, float)):
        text = str(value)
    elif isinstance(value, list):
        text = ", ".join(format_value(v) for v in value)
    elif isinstance(value, dict):
        text = json.dumps(value, ensure_ascii=False)
    else:
        text = str(value)
    return _CONTROL.sub("\ufffd", text)


def _infer_group0(group1: str) -> str:
    g = group1.lower()
    if g in _EXIF_GROUPS:
        return "EXIF"
    if g.startswith("xmp"):
        return "XMP"
    if g.startswith("iptc"):
        return "IPTC"
    if g.startswith("icc"):
        return "ICC_Profile"
    if g in ("system", "file"):
        return "File"
    if g in _MAKER_GROUPS:
        return "MakerNotes"
    return group1


def split_key(key: str) -> tuple[str, str, str]:
    """'EXIF:IFD0:Make' -> ('EXIF', 'IFD0', 'Make'); handles 0, 1 or 2+ group levels."""
    parts = key.split(":")
    name = parts[-1]
    groups = parts[:-1]
    if len(groups) >= 2:
        return groups[0], groups[1], name
    if len(groups) == 1:
        return _infer_group0(groups[0]), groups[0], name
    return "", "", name


def classify(group0: str, group1: str, name: str) -> str:
    g0, g1, n = group0.lower(), group1.lower(), name.lower()
    if g0 == "exiftool":
        return "ExifTool"
    if g1 == "gps" or (g0 in ("exif", "composite") and n.startswith("gps")):
        return "GPS"
    if g0 == "iptc" or g1.startswith("iptc"):
        return "IPTC"
    if g0 == "xmp" or g1.startswith("xmp"):
        return "XMP"
    if g0 == "makernotes" or g1 in _MAKER_GROUPS:
        return "MakerNotes"
    if g0.startswith("icc") or g1.startswith("icc"):
        return "ICC Profile"
    if g1 == "system":
        return "File System"
    if g0 == "composite":
        return "Composite"
    if g0 == "exif":
        return "EXIF"
    return "Format-Specific"


def topics_of(entry: MetadataEntry) -> list[str]:
    n = entry.name.lower()
    topics = []
    if n in CAMERA_NAMES:
        topics.append("Camera Information")
    if n in IMAGE_INFO_NAMES:
        topics.append("Image Information")
    if n in SOFTWARE_NAMES or n.startswith("history"):
        topics.append("Software Information")
    return topics


def categories_of(entry: MetadataEntry) -> list[str]:
    return [entry.category] + topics_of(entry)


def parse_exiftool_json(path: str, obj: dict, version: str = "", extracted_at: str = "") -> MetadataResult:
    result = MetadataResult(path=path, exiftool_version=version, extracted_at=extracted_at)
    for key, raw in obj.items():
        if key == "SourceFile":
            continue
        g0, g1, name = split_key(key)
        base = MetadataResult.base_name(name)
        entry = MetadataEntry(
            key=key, group0=g0, group1=g1, name=base, value=format_value(raw), raw=raw,
            category=classify(g0, g1, base),
        )
        result.entries.append(entry)
        if entry.category == "ExifTool":
            vals = raw if isinstance(raw, list) else [raw]
            if base.lower() in ("warning", "minorwarning"):
                result.warnings.extend(format_value(v) for v in vals)
            elif base.lower() == "error":
                result.errors.extend(format_value(v) for v in vals)
    return result


def derive_status(result: MetadataResult) -> tuple[str, str]:
    """Return (status, message) for an extraction result."""
    real = [e for e in result.entries if e.category not in ("ExifTool", "File System")
            and e.group1.lower() != "file"]
    if result.errors and not real:
        return "error", result.errors[0]
    if result.errors:
        return "warning", result.errors[0]
    if result.warnings:
        return "warning", result.warnings[0]
    if not real:
        return "warning", "No embedded metadata found beyond file-system information."
    return "ok", ""
