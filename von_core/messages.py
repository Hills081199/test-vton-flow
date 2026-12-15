"""User-facing messages per issue code (vi first, en second). Keep codes stable: the SaaS maps on them."""
from __future__ import annotations

MESSAGES = {
    "IMG_UNREADABLE": ("Không đọc được ảnh. Hãy tải lại ảnh JPG/PNG.", "Image could not be read. Upload a JPG/PNG."),
    "IMG_TOO_SMALL": ("Ảnh quá nhỏ. Hãy dùng ảnh có cạnh ngắn tối thiểu {min_px}px.", "Image too small. Short side must be at least {min_px}px."),
    "IMG_BLURRY": ("Ảnh bị mờ. Hãy giữ máy chắc tay và chụp lại.", "Image is blurry. Hold the camera steady and retake."),
    "IMG_TOO_DARK": ("Ảnh quá tối. Hãy chụp ở nơi đủ sáng.", "Image too dark. Retake in better light."),
    "IMG_TOO_BRIGHT": ("Ảnh bị cháy sáng. Hãy tránh ngược sáng/đèn quá mạnh.", "Image overexposed. Avoid strong backlight."),
    "NO_PERSON": ("Không tìm thấy người trong ảnh. Hãy chụp một người đứng rõ ràng.", "No person found. Take a photo of one clearly visible person."),
    "MULTIPLE_PERSONS": ("Ảnh có nhiều người. Hãy chụp chỉ một người.", "Several people detected. Only one person per photo."),
    "PERSON_TOO_SMALL": ("Người trong ảnh quá nhỏ. Hãy đứng gần hơn để cơ thể chiếm phần lớn khung hình.", "Person too small. Move closer so the body fills most of the frame."),
    "BACK_VIEW": ("Có vẻ bạn đang quay lưng. Hãy đứng quay mặt về phía máy ảnh.", "Looks like a back view. Face the camera."),
    "MISSING_SHOULDERS": ("Ảnh chưa thấy rõ hai vai. Hãy chụp lại thấy rõ phần thân trên.", "Both shoulders must be visible. Retake showing the upper body."),
    "MISSING_HIPS": ("Ảnh chưa thấy rõ phần hông. Hãy chụp lùi ra để thấy thân trên tới hông.", "Hips not visible. Step back so the torso down to the hips is visible."),
    "MISSING_KNEES": ("Ảnh chưa thấy rõ hai đầu gối. Để thử quần, hãy chụp thấy từ hông xuống tới chân; để thử cả áo và quần, hãy chụp toàn thân.", "Knees not clearly visible. To try on pants, show the body from the hips down to the feet; to try on a top and pants together, take a full-body photo."),
    "MISSING_ANKLES": ("Ảnh chưa thấy rõ cổ chân. Để thử quần, hãy chụp thấy từ hông xuống tới chân; để thử cả áo và quần, hãy chụp toàn thân.", "Ankles not clearly visible. To try on pants, show the body from the hips down to the feet; to try on a top and pants together, take a full-body photo."),
    "MISSING_FEET": ("Ảnh chưa thấy rõ cả hai bàn chân. Để thử giày dép, hãy chụp toàn thân thấy rõ hai bàn chân.", "Both feet must be visible to try on shoes. Take a full-body photo with both feet."),
    "FEET_CROPPED": ("Bàn chân bị cắt ở mép ảnh. Hãy chụp lùi ra để thấy trọn bàn chân.", "Feet are cut off at the image edge. Step back so the whole feet are in frame."),
    "FEET_TOO_SMALL": ("Bàn chân trong ảnh quá nhỏ, kết quả thử giày có thể kém chính xác.", "Feet are small in the image; shoe try-on may be less accurate."),
    "MISSING_ELBOWS": ("Không thấy rõ khuỷu tay, phần tay áo có thể không chính xác.", "Elbows not visible; sleeves may be less accurate."),
    "GARMENT_UNREADABLE": ("Không đọc được ảnh sản phẩm.", "Garment image could not be read."),
    "GARMENT_TOO_SMALL": ("Ảnh sản phẩm quá nhỏ (cạnh ngắn tối thiểu {min_px}px).", "Garment image too small (short side >= {min_px}px)."),
    "GARMENT_NOT_ISOLATED": ("Không tách được sản phẩm khỏi nền. Hãy dùng ảnh sản phẩm rõ ràng, nền đơn giản.", "Could not isolate the product. Use a clear product photo on a plain background."),
    "CONFLICTING_ITEMS": ("Không thể thử đồ liền thân (váy liền/jumpsuit) cùng lúc với áo hoặc quần.", "A one-piece cannot be combined with a top or bottom."),
    "DUPLICATE_CATEGORY": ("Mỗi loại đồ chỉ thử một món mỗi lần.", "Only one item per category per try-on."),
}


def render(code: str, **kwargs) -> tuple:
    vi, en = MESSAGES[code]
    return vi.format(**kwargs), en.format(**kwargs)
