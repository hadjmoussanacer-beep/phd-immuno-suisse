import truststore; truststore.inject_into_ssl()
import requests,sys,re,hashlib
UA={"User-Agent":"Mozilla/5.0 (compatible; PhDImmunoCH-Veille/1.0; usage personnel non commercial)","Accept-Language":"en,fr;q=0.8,de;q=0.6"}
name,u=sys.argv[1],sys.argv[2]
r=requests.get(u,headers=UA,timeout=30)
open(f"travail/html/{name}.html","w",encoding="utf-8").write(r.text)
print(r.status_code,len(r.text),r.url)
