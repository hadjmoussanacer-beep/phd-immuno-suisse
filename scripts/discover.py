import truststore; truststore.inject_into_ssl()
import requests,re,sys
UA={"User-Agent":"Mozilla/5.0 (compatible; PhDImmunoCH-Veille/1.0)","Accept-Language":"en,fr;q=0.8,de;q=0.6"}
pat=re.compile(r'(prospective\.ch[^"\' ]*|successfactors[^"\' ]*|myworkdayjobs[^"\' ]*|refline[^"\' ]*|umantis[^"\' ]*|jobs\.[a-z]+\.ch[^"\' ]*|smartrecruiters[^"\' ]*|greenhouse[^"\' ]*|lever\.co[^"\' ]*|personio[^"\' ]*|jobup[^"\' ]*|softgarden[^"\' ]*|join\.com[^"\' ]*|abacus[^"\' ]*|rss[^"\' ]*\.xml|/feed/?["\'])',re.I)
for u in sys.argv[1:]:
    try:
        r=requests.get(u,headers=UA,timeout=25); t=r.text
        hits=sorted(set(m[:110] for m in pat.findall(t)))[:8]
        print(r.status_code,len(t),r.url,"\n    ",hits)
    except Exception as e: print("ERR",u,str(e)[:100])
