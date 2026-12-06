import io
import urllib.parse

import boto3
from PIL import Image, ImageDraw, ImageFont, ImageOps

s3 = boto3.client("s3")

OUTPUT_BUCKET = "img-pipeline-in-2"
MAX_SIZE = (800, 800)            
WATERMARK_TEXT = "Hello"         
ALLOWED = (".jpg", ".jpeg", ".png")


def add_watermark(img):
    base = img.convert("RGBA")
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    font_size = max(14, base.width // 15)
    font = ImageFont.load_default(size=font_size)

    bbox = draw.textbbox((0, 0), WATERMARK_TEXT, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    margin = max(10, base.width // 40)
    x = base.width - text_w - margin - bbox[0]
    y = base.height - text_h - margin - bbox[1]

    # shadow first, then white text on top
    draw.text((x + 2, y + 2), WATERMARK_TEXT, font=font, fill=(0, 0, 0, 140))
    draw.text((x, y), WATERMARK_TEXT, font=font, fill=(255, 255, 255, 210))

    return Image.alpha_composite(base, overlay)


def lambda_handler(event, context):
    for record in event["Records"]:
        bucket = record["s3"]["bucket"]["name"]
        key = urllib.parse.unquote_plus(record["s3"]["object"]["key"])
        print(f"New file: {bucket}/{key}")

        if not key.lower().endswith(ALLOWED):
            print("Not a jpg/png, skipping")
            continue

        # 1. download the original
        obj = s3.get_object(Bucket=bucket, Key=key)
        img = Image.open(io.BytesIO(obj["Body"].read()))
        img = ImageOps.exif_transpose(img)   # fix phone photo rotation

        # 2. resize (keeps aspect ratio)
        img.thumbnail(MAX_SIZE)

        # 3. watermark
        img = add_watermark(img)

        # 4. save to memory
        buffer = io.BytesIO()
        if key.lower().endswith(".png"):
            img.save(buffer, format="PNG")
            content_type = "image/png"
        else:
            img.convert("RGB").save(buffer, format="JPEG", quality=85)
            content_type = "image/jpeg"
        buffer.seek(0)

        # 5. upload to the OUTPUT bucket (different bucket = no loop)
        s3.put_object(
            Bucket=OUTPUT_BUCKET,
            Key=key,
            Body=buffer,
            ContentType=content_type,
        )
        print(f"Saved processed image to {OUTPUT_BUCKET}/{key}")

    return {"statusCode": 200}
