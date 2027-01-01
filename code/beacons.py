"""The two public random numbers and the check of their signatures.
  A, the pulse of the NIST Randomness Beacon 2.0 stamped with the moment: its value is the SHA-512 value of all its fields, and NIST signs them with RSA.
  B, the round of the drand quicknet beacon five minutes later: its value is a BLS signature that a threshold of independent organisations makes together. For one round and one
     public key exactly one valid signature exists; it cannot be selected and does not exist before its time.
  python3 beacons.py --check   requests the values of the previous day, 18:00 UTC, and verifies both signatures"""
import base64, datetime as D, hashlib, json, os, sys, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); UTC = D.timezone.utc; NIST = "https://beacon.nist.gov/beacon/2.0/"
LATER = D.timedelta(minutes=5)            # interval between the pulse of NIST and the round of drand; NIST cannot know the later value
GENESIS, PERIOD = 1692803367, 3           # drand quicknet
KEY = "83cf0f2896adee7eb8b5f01fcad3912212c437e0073e911fb90022d3e760183c8c4b450b6a0a6c3ac6a5776a2d1064510d1fec758c921cc22b0e17e63aaf4bcb5ed66304de9cf809bd274ca73bab4af5a6e9c76a4bc09e76eae8991ef5ece45a"   # public key of quicknet

def read(u): return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "project-hakata"}), timeout=30).read().decode()

def der(b):
    """The parts of one DER sequence."""
    out = []
    while b:
        n, k = b[1], 2
        if n > 127: k += n - 128; n = int.from_bytes(b[2:k], "big")
        out.append((b[0], b[k:k + n])); b = b[k + n:]
    return out
def rsa_key(cert):
    """Modulus and exponent in an X.509 certificate."""
    tbs = der(der(der(cert)[0][1])[0][1]); info = der(tbs[6 if tbs[0][0] == 0xA0 else 5][1]); n, e = der(der(info[1][1][1:])[0][1]); return int.from_bytes(n[1], "big"), int.from_bytes(e[1], "big")
def certificate(name):
    """The certificate that the pulse names by its SHA-512 value: the copy in this folder, or the one that NIST serves if the certificate has been replaced."""
    for get in (lambda: open(os.path.join(HERE, "nist-certificate.pem")).read(), lambda: read(NIST + "certificate/" + name)):
        c = base64.b64decode("".join(l for l in get().split("\n") if l and "-----" not in l))
        if hashlib.sha512(c).hexdigest() == name.lower(): return c
    raise ValueError("no certificate with the name given in the pulse")
def nist_true(p):
    """The signature of NIST under all fields of the pulse, and the output value as the SHA-512 value of both (NIST IR 8213)."""
    i = lambda n, k=4: n.to_bytes(k, "big"); t = lambda b: i(len(b)) + b; h = lambda x: t(bytes.fromhex(x)); s = lambda x: t(x.encode()); e = p["external"]
    m = (s(p["uri"]) + s(p["version"]) + i(p["cipherSuite"]) + i(p["period"]) + h(p["certificateId"]) + i(p["chainIndex"], 8) + i(p["pulseIndex"], 8) + s(p["timeStamp"]) + h(p["localRandomValue"])
         + h(e["sourceId"]) + i(e["statusCode"]) + h(e["value"]) + b"".join(h(x["value"]) for x in p["listValues"]) + h(p["precommitmentValue"]) + i(p["statusCode"]))
    sig = bytes.fromhex(p["signatureValue"]); n, x = rsa_key(certificate(p["certificateId"])); size = (n.bit_length() + 7) // 8
    want = bytes.fromhex("3051300d060960864801650304020305000440") + hashlib.sha512(m).digest()
    return hashlib.sha512(m + sig).hexdigest().upper() == p["outputValue"].upper() and pow(int.from_bytes(sig, "big"), x, n).to_bytes(size, "big") == b"\0\1" + b"\xff" * (size - len(want) - 3) + b"\0" + want
def drand_true(n, sig):
    """The BLS signature on the curve BLS12-381 under the number of the round (scheme bls-unchained-g1-rfc9380)."""
    from py_ecc.bls.hash_to_curve import hash_to_G1; from py_ecc.bls.point_compression import decompress_G1, decompress_G2; from py_ecc.optimized_bls12_381 import G2, pairing, multiply, curve_order, is_inf
    k = bytes.fromhex(KEY); key = decompress_G2((int.from_bytes(k[:48], "big"), int.from_bytes(k[48:], "big"))); s = decompress_G1(int.from_bytes(bytes.fromhex(sig), "big"))
    if is_inf(s) or not is_inf(multiply(s, curve_order)): return False
    return pairing(G2, s) == pairing(key, hash_to_G1(hashlib.sha256(n.to_bytes(8, "big")).digest(), b"BLS_SIG_BLS12381G1_XMD:SHA-256_SSWU_RO_NUL_", hashlib.sha256))

def nist(s):
    """The pulse of NIST stamped exactly s, or None while it does not exist or is not signed by NIST. Its value: 128 characters, digits and capital letters A to F."""
    stamp = s.strftime("%Y-%m-%dT%H:%M:%S.000Z")
    try:
        p = json.loads(read(f"{NIST}pulse/time/{int(s.timestamp()) * 1000}"))["pulse"]
        if p["timeStamp"] != stamp: print("NIST gave another time:", p["timeStamp"])
        elif not nist_true(p): print("The signature of NIST is not valid.")
        else: return {"beacon": "NIST Randomness Beacon 2.0", "chain": p["chainIndex"], "number": p["pulseIndex"], "time": stamp, "value": p["outputValue"].upper(), "signature_checked": True, "answer": p}
    except (OSError, ValueError, KeyError) as e: print("NIST:", type(e).__name__, e)
def drand(s):
    """The first round of drand quicknet at or after s, or None while it does not exist or its signature does not hold. Its value: 96 characters, digits and small letters a to f."""
    n = -(-(int(s.timestamp()) - GENESIS) // PERIOD) + 1
    try:
        d = json.loads(read(f"https://api.drand.sh/v2/beacons/quicknet/rounds/{n}"))
        if d["round"] != n: print("drand gave another round:", d["round"])
        elif not drand_true(n, d["signature"]): print("The signature of drand is not valid.")
        else: return {"beacon": "drand quicknet", "number": n, "time": D.datetime.fromtimestamp(GENESIS + (n - 1) * PERIOD, UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "value": d["signature"].lower(), "signature_checked": True}
    except (OSError, ValueError, KeyError) as e: print("drand:", type(e).__name__, e)
def joined(raw):
    """SHA-256 of the characters of A, a vertical bar and the characters of B; with one of them missing, of the characters of the other alone. 64 characters, digits and small letters."""
    return hashlib.sha256("|".join(x["value"] for x in raw).encode("ascii")).hexdigest()

if __name__ == "__main__":
    s = (D.datetime.now(UTC) - D.timedelta(days=1)).replace(hour=18, minute=0, second=0, microsecond=0); raw = [nist(s), drand(s + LATER)]
    for name, x in zip(("NIST", "drand"), raw): print(name, "value received, signature valid: " + f"{x['number']}, {x['time']}" if x else "no valid value")
    sys.exit(0 if all(raw) else 1)
