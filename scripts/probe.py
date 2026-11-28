import truststore; truststore.inject_into_ssl()
import requests,sys
UA={"User-Agent":"Mozilla/5.0 (compatible; PhDImmunoCH-Veille/1.0; usage personnel non commercial)","Accept-Language":"en,fr;q=0.8,de;q=0.6"}
for u in sys.argv[1:]:
    try:
        r=requests.get(u,headers=UA,timeout=25)
        t=r.text
        print(r.status_code,len(t),u, 'JobPosting' in t, 'cf-chl' in t or 'Just a moment' in t)
    except Exception as e: print('ERR',u,e)
