"""Publica um post (carrossel ou imagem única) no Instagram do Torque.
Uso: python3 publish.py T01 [--dry-run]
Token: Network secret em graph.facebook.com, ou variável de ambiente IG_TOKEN."""
import glob, json, os, sys, time, urllib.parse, urllib.request

IG = "17841480741786584"  # @torquecrm
API = "https://graph.facebook.com/v26.0"
REF = os.environ.get("IG_REF", "main")  # branch de onde as imagens são servidas
RAW = f"https://raw.githubusercontent.com/fabiomilennials1234-a11y/torque-instagram/{REF}/posts"

TOKEN = os.environ.get("IG_TOKEN", "").strip()

def call(path, method="GET", **params):
    if TOKEN: params["access_token"] = TOKEN
    data = urllib.parse.urlencode(params).encode() if method == "POST" else None
    url = f"{API}/{path}" + ("" if method == "POST" else "?" + urllib.parse.urlencode(params))
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=data, method=method), timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"Erro {e.code} em {path}: {e.read().decode()}")

def wait_ready(cid):
    for _ in range(30):
        st = call(cid, fields="status_code").get("status_code")
        if st == "FINISHED": return
        if st == "ERROR": sys.exit(f"Container {cid} com erro")
        time.sleep(3)
    sys.exit(f"Container {cid} não ficou pronto")

def main():
    post = sys.argv[1]; dry = "--dry-run" in sys.argv
    here = os.path.dirname(os.path.abspath(__file__))
    slides = sorted(glob.glob(f"{here}/posts/{post}/slide*.jpg"), key=lambda p: int(p.split("slide")[-1][:-4]))
    caption = open(f"{here}/posts/{post}/legenda.txt").read().strip()
    urls = [f"{RAW}/{post}/{os.path.basename(s)}" for s in slides]
    if dry:
        print(json.dumps({"post": post, "urls": urls, "caption": caption[:200]}, ensure_ascii=False, indent=1)); return
    if len(urls) == 1:
        cid = call(f"{IG}/media", "POST", image_url=urls[0], caption=caption)["id"]
    else:
        kids = [call(f"{IG}/media", "POST", image_url=u, is_carousel_item="true")["id"] for u in urls]
        for k in kids: wait_ready(k)
        cid = call(f"{IG}/media", "POST", media_type="CAROUSEL", children=",".join(kids), caption=caption)["id"]
    wait_ready(cid)
    mid = call(f"{IG}/media_publish", "POST", creation_id=cid)["id"]
    print(json.dumps({"post": post, "media_id": mid, "permalink": call(mid, fields="permalink").get("permalink")}))

if __name__ == "__main__":
    main()
