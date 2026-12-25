import os,re,io,sys,tempfile
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.update(DB_PATH=os.path.join(tempfile.mkdtemp(),'t.db'),ADMIN_PASSWORD='secret123')
import app
def login(u,p):
    c=app.app.test_client(); c.post('/login',data=dict(username=u,password=p,remember='on'))
    return c,{'X-CSRF':re.search(r'BOOT0="([^"]+)"',c.get('/').get_data(as_text=True))[1]}
a,A=login('admin','secret123')
print(a.post('/api/cashier-password',json={'password':'123456'},headers=A).status_code,a.post('/api/users',json=dict(name='d',username='drv',password='123456'),headers=A).status_code)
c,C=login('cashier','123456'); d,D=login('drv','123456'); u=app.app.test_client(); png=b'\x89PNG\r\n\x1a\nz'
t=u.post('/order',data=dict(name='منى',phone='01000000000',kind='delivery',address='x',request='شاورما\nعصير')).json['token']
i=u.get('/order/'+t).json['id']
print(c.post(f'/api/web/{i}/price',json=dict(items=[['شاورما',80],['عصير',20]],fee=15,wallet_id=2,cashier_id=1),headers=C).json)
print(u.post(f'/order/{t}/answer',data={'ok':'1'}).json,u.get('/order/'+t).json['wallet']['number'])
print(u.post(f'/order/{t}/proof',data={'sender':'01011111111','proof':(io.BytesIO(png),'a.png')}).json)
print(len(d.get('/api/state').json['orders']),d.post(f'/api/web/{i}/pay',data={'ref':'x9','sender':'01011111111'},headers=D).json)
r=a.get('/api/invoices?num=01011111111&kind=delivery&from=2000-01-01T00:00').json['rows'][0]; print(r['amount'],r['fee'],r['driver'],r['cashier'])
print(a.post('/api/wallets/2',json={'owner':'جديد','number':'01130281318'},headers=A).json,c.get('/api/state').status_code,c.get('/order-qr.svg').status_code,c.get('/api/invoices').status_code,u.get('/order').status_code)
