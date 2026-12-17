import time
from app.services.food_vision_service import analyze_food_image

url = '/uploads/1793692822360_448f1f24.jpg'
print('test image:', url)
t0 = time.time()
try:
    r = analyze_food_image(None, url)
    print('total time %.1f sec' % (time.time() - t0))
    print('recognized:', r['recognized'])
    print('matched %d/%d, total %.1f kcal' % (r['matched_count'], r['total_count'], r['total_calories']))
    print()
    for it in r['items']:
        flag = 'OK ' if it['matched'] else 'MISS'
        est = it['estimated']
        print('  [%s] %s -> matched_name=%s | %sg | %.1f kcal' % (
            flag, it['name'], it.get('matched_name'), it['amount'], est['calories']))
except Exception as e:
    print('exception (%.1f sec):' % (time.time() - t0), type(e).__name__, str(e)[:300])
