import app, re

c = app.app.test_client()
with c.session_transaction() as sess:
    sess['logged_in'] = True

resp = c.get('/dashboard')
print('status', resp.status_code)
html = resp.data.decode('utf-8')
# extract all stats-card blocks and list their titles/numbers
cards = re.findall(r'<div class="stats-card".*?<div class="stats-title">(.*?)</div>.*?<div class="stats-number".*?>(.*?)</div>', html, re.S)
print('cards:')
for title, number in cards:
    print(' -', title.strip(), '=>', number.strip())

# look for card link or emoji explicitly
print('contains /job-orders?', '/job-orders' in html)
print('contains emoji?', '📋' in html)
print('preview around /job-orders:')
idx = html.find('/job-orders')
if idx != -1:
    print(html[idx:idx+300])

m = re.search(r'JOB-ORDERS.*?<div class="stats-number".*?>(\d+)<', html, re.S)
print('job-order regex found', m.group(1) if m else 'none')
