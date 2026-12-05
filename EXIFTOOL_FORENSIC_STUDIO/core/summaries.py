"""Field groupings used by the Image, Camera and Media pages."""
from __future__ import annotations

from typing import Optional

from core.models import MetadataResult

Field = tuple  # (label, value | None)


def _f(r: MetadataResult, label: str, *names: str) -> Field:
    v = r.value(*names)
    return (label, v if v != "" else None)


def media_kind(r: MetadataResult) -> str:
    mime = r.mime.lower()
    for k in ("image", "video", "audio"):
        if mime.startswith(k + "/"):
            return k
    if mime in ("application/pdf",):
        return "document"
    return "other" if mime else "unknown"


def image_information(r: MetadataResult) -> list[Field]:
    return [
        _f(r, "File type", "FileType"), _f(r, "MIME type", "MIMEType"),
        _f(r, "Dimensions", "ImageSize"), _f(r, "Width", "ImageWidth", "ExifImageWidth"),
        _f(r, "Height", "ImageHeight", "ExifImageHeight"), _f(r, "Megapixels", "Megapixels"),
        _f(r, "Orientation", "Orientation"), _f(r, "Colour space", "ColorSpace"),
        _f(r, "ICC profile", "ProfileDescription"), _f(r, "Bit depth", "BitsPerSample", "BitDepth"),
        _f(r, "Compression", "Compression"), _f(r, "X resolution", "XResolution"),
        _f(r, "Y resolution", "YResolution"), _f(r, "Resolution unit", "ResolutionUnit"),
    ]


def exposure_information(r: MetadataResult) -> list[Field]:
    return [
        _f(r, "Camera make", "Make"), _f(r, "Camera model", "Model"),
        _f(r, "Lens", "LensModel", "LensID", "Lens", "LensInfo"),
        _f(r, "Exposure time (shutter)", "ExposureTime", "ShutterSpeed"),
        _f(r, "Aperture (f-number)", "FNumber", "Aperture"), _f(r, "ISO", "ISO"),
        _f(r, "Focal length", "FocalLength"), _f(r, "Focal length (35 mm equiv.)", "FocalLengthIn35mmFormat"),
        _f(r, "Flash", "Flash"), _f(r, "Exposure program", "ExposureProgram"),
        _f(r, "Metering mode", "MeteringMode"), _f(r, "White balance", "WhiteBalance"),
        _f(r, "Exposure compensation", "ExposureCompensation"),
    ]


def capture_and_editing(r: MetadataResult) -> list[Field]:
    return [
        _f(r, "Original capture time (DateTimeOriginal)", "DateTimeOriginal"),
        _f(r, "CreateDate", "CreateDate"), _f(r, "ModifyDate", "ModifyDate"),
        _f(r, "Software", "Software"), _f(r, "Creator tool (XMP)", "CreatorTool"),
        _f(r, "Processing software", "ProcessingSoftware"), _f(r, "Host computer", "HostComputer"),
        _f(r, "Edit history agent (XMP)", "HistorySoftwareAgent"),
        _f(r, "Artist / creator", "Artist", "Creator"), _f(r, "Copyright", "Copyright", "Rights"),
    ]


def camera_body(r: MetadataResult) -> list[Field]:
    return [
        _f(r, "Make", "Make"), _f(r, "Model", "Model"),
        _f(r, "Body serial number", "SerialNumber", "BodySerialNumber", "CameraSerialNumber", "InternalSerialNumber"),
        _f(r, "Firmware version", "FirmwareVersion"), _f(r, "Owner name", "OwnerName", "CameraOwnerName"),
        _f(r, "Image unique ID", "ImageUniqueID"), _f(r, "Shutter count", "ShutterCount"),
        _f(r, "Device model (alt.)", "DeviceModel", "CameraModelName"),
    ]


def camera_lens(r: MetadataResult) -> list[Field]:
    return [
        _f(r, "Lens make", "LensMake"), _f(r, "Lens model", "LensModel"), _f(r, "Lens ID", "LensID"),
        _f(r, "Lens info", "LensInfo"), _f(r, "Lens serial number", "LensSerialNumber"),
        _f(r, "Focal length", "FocalLength"), _f(r, "Focal length (35 mm equiv.)", "FocalLengthIn35mmFormat"),
        _f(r, "Maximum aperture", "MaxApertureValue"), _f(r, "Field of view", "FieldOfView"),
    ]


def camera_exposure(r: MetadataResult) -> list[Field]:
    return [
        _f(r, "Exposure time", "ExposureTime"), _f(r, "Aperture (f-number)", "FNumber", "Aperture"),
        _f(r, "ISO", "ISO"), _f(r, "Exposure program", "ExposureProgram"), _f(r, "Exposure mode", "ExposureMode"),
        _f(r, "Exposure compensation", "ExposureCompensation"), _f(r, "Metering mode", "MeteringMode"),
        _f(r, "Brightness value", "BrightnessValue"),
    ]


def camera_shooting(r: MetadataResult) -> list[Field]:
    return [
        _f(r, "Flash", "Flash"), _f(r, "White balance", "WhiteBalance"), _f(r, "Light source", "LightSource"),
        _f(r, "Scene capture type", "SceneCaptureType"), _f(r, "Digital zoom ratio", "DigitalZoomRatio"),
        _f(r, "Subject distance", "SubjectDistance"), _f(r, "Sensing method", "SensingMethod"),
    ]


def video_information(r: MetadataResult) -> list[Field]:
    return [
        _f(r, "File type", "FileType"), _f(r, "MIME type", "MIMEType"), _f(r, "Major brand", "MajorBrand"),
        _f(r, "Duration", "Duration", "MediaDuration"), _f(r, "Dimensions", "ImageSize"),
        _f(r, "Frame rate", "VideoFrameRate"), _f(r, "Rotation", "Rotation"),
        _f(r, "Video codec", "CompressorID", "CompressorName", "VideoCodec", "VideoCodecID"),
        _f(r, "Average bitrate", "AvgBitrate", "VideoBitrate"),
        _f(r, "Audio format", "AudioFormat", "AudioCodecID"), _f(r, "Audio channels", "AudioChannels"),
        _f(r, "Audio sample rate", "AudioSampleRate"),
        _f(r, "Create date", "CreateDate"), _f(r, "Modify date", "ModifyDate"),
        _f(r, "Media create date", "MediaCreateDate"), _f(r, "Track create date", "TrackCreateDate"),
        _f(r, "Encoder / software", "Encoder", "Software", "WritingApplication"),
        _f(r, "Device make", "Make"), _f(r, "Device model", "Model"),
        _f(r, "GPS coordinates", "GPSCoordinates", "GPSPosition"),
        _f(r, "Title", "Title"), _f(r, "Comment / description", "Comment", "Description"),
    ]


def audio_information(r: MetadataResult) -> list[Field]:
    return [
        _f(r, "File type", "FileType"), _f(r, "MIME type", "MIMEType"),
        _f(r, "Title", "Title"), _f(r, "Artist", "Artist"), _f(r, "Album", "Album"),
        _f(r, "Album artist", "AlbumArtist", "Band"), _f(r, "Track", "Track", "TrackNumber"),
        _f(r, "Genre", "Genre"), _f(r, "Year / date", "Year", "RecordingTime", "Date", "ContentCreateDate"),
        _f(r, "Composer", "Composer"), _f(r, "Duration", "Duration"),
        _f(r, "Audio format / codec", "AudioFormat", "Encoding", "AudioCodecID"),
        _f(r, "Bitrate", "AudioBitrate", "AvgBitrate", "NominalBitrate"),
        _f(r, "Sample rate", "SampleRate", "AudioSampleRate"), _f(r, "Channels", "NumChannels", "Channels", "AudioChannels"),
        _f(r, "Bits per sample", "BitsPerSample"), _f(r, "Encoder / software", "Encoder", "EncodedBy", "Software"),
        _f(r, "Comment", "Comment"), _f(r, "Copyright", "Copyright"),
    ]


def _int(text: str):
    import re
    m = re.match(r"^\s*(\d+)\s*$", text or "")
    return int(m.group(1)) if m else None


def image_indicators(r: MetadataResult) -> list[str]:
    """Neutral observations about editing / provenance. These are leads, never conclusions."""
    out: list[str] = []
    exif_entries = [e for e in r.entries if e.category == "EXIF"]
    if not exif_entries:
        out.append("No EXIF block was found. Metadata may never have been written, or it may have been "
                   "stripped by software or a sharing platform; this tool cannot tell which.")
    sw = r.value("Software")
    if sw:
        out.append(f"Software tag: “{sw}”. This names the program/firmware that last wrote this tag; it can be camera "
                   "firmware or editing software, and it can be changed by anyone.")
    hist = [e for e in r.entries if e.name.lower() == "historyaction"]
    if hist:
        out.append(f"XMP edit history is present ({len(hist)} action entries). It describes edits claimed by the "
                   "software that wrote it.")
    for e in r.entries:
        if e.group1.lower() == "photoshop" or e.name.lower() == "photoshopthumbnail":
            out.append("Photoshop-style resource block present (Adobe-format metadata).")
            break
    ew, eh = _int(r.value("ExifImageWidth")), _int(r.value("ExifImageHeight"))
    w, h = _int(r.value("ImageWidth")), _int(r.value("ImageHeight"))
    if ew and eh and w and h and (ew, eh) != (w, h) and (ew, eh) != (h, w):
        out.append(f"EXIF-recorded dimensions ({ew}×{eh}) differ from the actual image dimensions ({w}×{h}). "
                   "This can occur when software crops/resizes an image without updating EXIF.")
    mn = [e for e in r.entries if e.category == "MakerNotes"]
    if mn:
        out.append(f"A manufacturer MakerNotes block is present ({len(mn)} tags).")
    out.append("These indicators are leads for further examination. None of them proves or disproves authenticity.")
    return out
