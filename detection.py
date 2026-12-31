import cv2
import sqlite3
import numpy as np

def load_templates():

    templates = {}

    conn = sqlite3.connect("pokedexData.db")

    cursor = conn.cursor()

    cursor.execute("""
        SELECT p.name, p.match_threshold, t.path
        FROM pokemon p
        JOIN templates t
        ON p.name = t.pokemon_name
    """)

    rows = cursor.fetchall()

    orb = cv2.ORB_create()

    for name, threshold, path in rows:

        img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)

        if img is None:
            print(f"[WARN] Template image not found: {path}")
            continue

        img = cv2.resize(img, (200, 200))

        kp, des = orb.detectAndCompute(img, None)

        if des is None:
            continue

        templates[name] = {
            "des": des,
            "kp": kp,
            "img": img,
            "threshold": threshold
        }

    conn.close()

    return templates


def detect(frame, templates):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    orb = cv2.ORB_create()

    kp2, des2 = orb.detectAndCompute(gray, None)

    if des2 is None or len(kp2) < 4:
        return None, 0

    bf = cv2.BFMatcher(
        cv2.NORM_HAMMING,
        crossCheck=False
    )

    best_name = None
    best_score = 0

    for name, template in templates.items():

        kp1 = template["kp"]
        des1 = template["des"]
        threshold = template["threshold"]

        matches = bf.knnMatch(
            des1,
            des2,
            k=2
        )

        good = []

        for m, n in matches:

            if m.distance < 0.70 * n.distance:
                good.append(m)

        if len(good) < 4:
            continue

        src_pts = np.float32(
            [kp1[m.queryIdx].pt for m in good]
        ).reshape(-1, 1, 2)

        dst_pts = np.float32(
            [kp2[m.trainIdx].pt for m in good]
        ).reshape(-1, 1, 2)

        M, mask = cv2.findHomography(
            src_pts,
            dst_pts,
            cv2.RANSAC,
            5.0
        )

        if M is None or mask is None:
            continue

        inliers = int(mask.sum())
        
        print(
            f"{name}: {inliers} inliers "
            f"(threshold: {threshold})"
        )

        # Use the database threshold
        if inliers < threshold:
            continue

        if inliers > best_score:
            best_score = inliers
            best_name = name

    if best_name is not None:
        return best_name, best_score

    return None, 0