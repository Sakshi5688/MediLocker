import base64
from io import BytesIO

import qrcode
import qrcode.image.svg


def qr_data_uri(text):
    """Return the QR code as an SVG image that can go straight into an <img> tag."""
    image = qrcode.make(text, image_factory=qrcode.image.svg.SvgPathFillImage, border=4)
    buffer = BytesIO()
    image.save(buffer)
    return "data:image/svg+xml;base64," + base64.b64encode(buffer.getvalue()).decode()
