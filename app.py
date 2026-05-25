from flask import Flask, jsonify
import os

app = Flask(__name__)

STOCK_FILES = {
    "vpn": "vpn.txt",
    "fivem": "fivem.txt",
    "rockstar": "rockstar.txt"
}

@app.route("/")
def home():
    return jsonify({
        "status": "online",
        "message": "XYZ Generator API works"
    })

@app.route("/stock")
def stock():
    data = {}
    for name, file in STOCK_FILES.items():
        if os.path.exists(file):
            with open(file, "r", encoding="utf-8") as f:
                data[name] = len([x for x in f.read().splitlines() if x.strip()])
        else:
            data[name] = 0
    return jsonify(data)

@app.route("/generate/<product>")
def generate(product):
    if product not in STOCK_FILES:
        return jsonify({"error": "Invalid product"}), 400

    file = STOCK_FILES[product]

    if not os.path.exists(file):
        return jsonify({"error": "No stock file"}), 404

    with open(file, "r", encoding="utf-8") as f:
        lines = [x.strip() for x in f.read().splitlines() if x.strip()]

    if not lines:
        return jsonify({"error": "No stock"}), 404

    item = lines[0]
    remaining = lines[1:]

    with open(file, "w", encoding="utf-8") as f:
        f.write("\n".join(remaining))

    return jsonify({
        "product": product,
        "item": item,
        "remaining": len(remaining)
    })

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
