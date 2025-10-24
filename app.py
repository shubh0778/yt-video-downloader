from flask import Flask, render_template, request, send_file
import yt_dlp
import os
import uuid

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/process', methods=['POST'])
def process_url():
    url = request.form['url']
    ydl_opts = {'quiet': True}
    formats = []
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            for f in info.get('formats', []):
                # Show formats with audio+video if possible; else, show all
                if f.get('acodec') != 'none' and f.get('vcodec') != 'none':
                    formats.append({
                        'format_id': f['format_id'],
                        'resolution': f.get('resolution') or f.get('height'),
                        'ext': f.get('ext')
                    })
            if not formats:
                for f in info.get('formats', []):
                    formats.append({
                        'format_id': f['format_id'],
                        'resolution': f.get('resolution') or f.get('height'),
                        'ext': f.get('ext')
                    })
        return render_template('formats.html', info=info, formats=formats, url=url)
    except Exception as e:
        error = f"Failed to process URL: {str(e)}"
        return render_template("downloaded.html", message=error)

@app.route('/download/<format_id>')
def download_format(format_id):
    url = request.args.get('url')
    lang = request.args.get('lang', '')  # User-selected language
    if not url or not format_id:
        msg = "❌ Invalid request: missing parameters"
        return render_template("downloaded.html", message=msg)

    temp_filename = f"temp_{uuid.uuid4().hex}"
    try:
        # If user chose a language, try to use it in format filter
        if lang:
            ydl_format = f"{format_id}/bestaudio[language='{lang}']"
        else:
            ydl_format = format_id
        ydl_opts = {
            'format': ydl_format,
            'outtmpl': temp_filename,
            'quiet': True,
            'merge_output_format': 'mp4',
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        possible_exts = ['.mp4', '.webm', '.m4a', '.mp3']
        for ext in possible_exts:
            if os.path.exists(temp_filename + ext):
                download_file = temp_filename + ext
                break
        else:
            download_file = temp_filename
        return send_file(download_file, as_attachment=True)
    except Exception as e:
        return render_template("downloaded.html", message=f"❌ Download failed: {str(e)}")
    finally:
        for ext in ['', '.mp4', '.webm', '.m4a', '.mp3']:
            try:
                fpath = temp_filename + ext
                if os.path.exists(fpath):
                    os.remove(fpath)
            except Exception:
                pass

if __name__ == '__main__':
    app.run(debug=True)
