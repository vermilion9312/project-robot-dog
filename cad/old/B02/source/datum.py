"""Right-side neutral alignment guide. Metric page; verify printed scale before use."""
from kin import *
def template():
    out=['''<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">
<title>B02 · 오른쪽 다리 중립 맞춤표</title>
<style>text{font-family:'Malgun Gothic','Noto Sans KR',sans-serif;font-size:3.25px;fill:#1b2b34} .b{font-size:5.3px;font-weight:700}.sub{font-size:3px;fill:#455b66}.t{font-size:3.45px;font-weight:700}.r{fill:#b52b21;font-weight:bold}.dash{stroke-dasharray:1 1;stroke:#9cabb1;stroke-width:.24;fill:none}</style>
<rect width="210" height="297" fill="white"/>
<text class="b" x="12" y="13">B02　오른쪽 앞다리　/　중립 맞춤표</text>
<text class="r" x="163" y="13">1 : 1　　A4　　mm</text>
<text x="12" y="21">로봇 오른쪽에서 축을 따라 봅니다. 전방은 종이 오른쪽입니다. 인쇄 설정에서 100%와 실제 크기를 선택하세요.</text>
<path stroke="#b52b21" stroke-width=".4" fill="none" d="M166 34H195l-4 -2m4 2l-4 2"/>
<text x="172" y="32" class="r">전방 +X</text>
<rect x="90" y="32.55" width="73" height="64" rx="5" fill="#f0f3f4" stroke="#a6b4bb" stroke-width=".25"/>
<path d="M105 28V258 M15 75H192" class="dash"/>
</svg>'''.replace('</svg>','')]
    def xy(q):return 105+q[0],75-q[1]
    def line(a,b,color='#2f3e49',w=.45):
        x,y=xy(a);s,t=xy(b);out.append(f'<path d="M{x} {y}L{s} {t}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round"/>')
    def word(x,y,str_,style='sub'):
        out.append(f'<text x="{x}" y="{y}" class="{style}">{str_}</text>')
    def mark(p):
        x,y=xy(p)
        out.append(f'<circle cx="{x}" cy="{y}" r="3.1" stroke="#aa3126" stroke-width=".4" fill="white"/><path d="M{x-4.5} {y}h9 M{x} {y-4.5}v9" stroke="#18232a" stroke-width=".28"/>')
    f=(FOOT[0],FOOT[2])
    for a,b,col,w in [(H0,N,'#e0e7e9',11),(K0,A,'#c8ced0',6),(A,B,'#abb6bb',6),(B,H0,'#f4cbbe',8),(H0,P,'#f4cbbe',8),(P,Q,'#bed4de',3),(N,Q,'#f4cbbe',6),(N,f,'#e0e7e9',7)]:
        line(a,b,col,w)
        line(a,b,'#273b4a',.36)
    line(H0,K0)
    for p in [H0,K0,P,Q,N,A,B,f]:
        mark(p)
    for c in [H0,K0]:
        for p in plus(c):
            x,y=xy(p)
            out.append(f'<circle cx="{x}" cy="{y}" r="1.75" stroke="#334957" stroke-width=".26" fill="none"/>')
    word(17,52,'U  (−27, +20)','t');word(17,58,'긴 링크 위쪽 피벗')
    line((-51,20),(-32,20),'#76858c',.24)
    word(168,76,'K  (+43, 0)','t');word(168,82,'크랭크 서보')
    word(116,88,'H  (0, 0)','t');word(116,94,'허벅지 서보')
    word(166,54,'B  (+17, +26)','t');word(166,60,'A  (+43, +17)','t');word(166,66,'A–B   27.51')
    word(14,97,'U–L   109.00','r');word(14,103,'두 축의 중심 거리')
    word(96,139,'H–N   114.24','t')
    word(12,140,'L  (−78, −76.33)','t');word(12,145,'아래쪽 피벗')
    word(66,170,'N  (−57, −99)','t');word(69,175,'무릎 축')
    word(160,230,'발바닥 기준점','t');word(160,236,'F  (+50, −168)','t')
    word(12,219,'혼 맞춤','r');word(12,225,'점선 교차점이 허벅지 축입니다. H와 K 주변의 작은 원은')
    word(12,230,'혼 볼트 자리입니다. 선은 축을 이은 기준선으로 외곽 형상과 다릅니다.')
    word(12,238,'전원을 분리하고 각 부품의 중심을 대조하세요.','t')
    word(12,244,'연결봉을 끼우려고 모터를 비틀거나 강제로 당기지 마세요.')
    out.append('<path d="M12 263H198" stroke="#81969f" stroke-width=".28"/><path d="M14 280h50M14 277v6M64 277v6" stroke="#293b49" stroke-width=".4"/>')
    word(14,274,'50 mm 길이 검사용','t')
    word(76,276,'인쇄 후 왼쪽 눈금을 먼저 재세요. 50 mm가 맞지 않으면 치수표만 참조합니다.')
    word(76,282,'고정판은 별도입니다. P01의 M6 구멍은 수직 간격 64 mm입니다.')
    out.append('</svg>')
    (D/'Neutral.svg').write_text(''.join(out),'utf8')
if __name__=='__main__':template()
