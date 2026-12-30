"""Horizontal shaft section from SolidCraft meshes with the candidate installation envelope."""
from spring_clearance import *
def contours():
    meta=read('evidence/meta.json')
    for k,v,f in snapshot(SOURCE['leg']):
        if not v[:,0].min()<36<v[:,0].max() or v[:,1].max()<-68 or v[:,2].max()<-20:continue
        m=make(v[:,[1,2,0]],f)
        sect=m.slice(36)
        if sect.is_empty():continue
        yield k,meta[k]['category'],sect.to_polygons()
def section():
    pts=[]
    for k,category,curves in contours():
        fill='#93b6ec' if k=='P01_Dock' else '#6fc9b8' if k=='P10_Saddle' else '#d3d9df' if category=='print' else '#e7e9ee'
        d=''.join('M'+' L'.join(f'{x:.4f},{z:.4f}'for x,z in poly)+'Z' for poly in curves)
        pts.append(f'<path d="{d}" fill="{fill}" fill-rule="evenodd" stroke="#58646f" stroke-width=".12"><title>{k}</title></path>')
    # x_screen = 522 + 9.2 y, y_screen = 556 - 9.2 z
    return """<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="756" viewBox="0 0 1080 756" font-family="Malgun Gothic, sans-serif" fill="#182634">
    <title>PA4-L 어깨 보조 스프링 설치 공간</title>
    <defs><clipPath id="crop"><rect x="32" y="126" width="604" height="560" rx="13"/></clipPath>
    <marker id="arr" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto-start-reverse"><path d="M0,0 L6,3 L0,6Z" fill="#c05318"/></marker></defs>
    <rect width="1080" height="756" fill="#fbfbf9"/>
    <text x="32" y="38" font-size="15" font-weight="bold" fill="#b12b21">PA4-L　 /　 HTD-45H　 /　 오른쪽 앞다리</text>
    <text x="32" y="87" font-size="32" font-weight="bold">벌림축 안쪽 스프링 설치 공간</text>
    <text x="1040" y="82" text-anchor="end" font-size="16" fill="#566471">중립 자세　 ·　 로컬 X = 36 mm 단면</text>
    <g clip-path="url(#crop)"><rect width="648" height="706" fill="#f0f2f5"/>
    <g transform="translate(522 556) scale(9.2 -9.2)">""" + ''.join(pts)+"""
    <g stroke="#b34716" stroke-width=".2" stroke-dasharray=".6 .35" fill="#ec9153" fill-opacity=".54">
    <rect x="-33" y="37" width="17" height="5"/><rect x="-36.5" y="-9.5" width="16.25" height="5.5"/>
    <rect x="-31.4" y="-4" width="10.8" height="41" fill="#fbb765" fill-opacity=".42"/></g>
    <path d="M-26,37 V-4" stroke="#bd5520" stroke-width=".14" stroke-dasharray=".7 .5"/>
    <circle cx="-26" cy="37" r=".65" fill="#b44812"/><circle cx="-26" cy="-4" r=".65" fill="#b44812"/>
    <circle cx="0" cy="0" r="1.2" fill="#fafafa" stroke="#283748" stroke-width=".28"/>
    <path d="M-2,0 H2 M0,-2 V2" stroke="#172535" stroke-width=".18"/>
    </g>
    <g stroke="#c05318" fill="none" stroke-width="1.8" marker-start="url(#arr)" marker-end="url(#arr)">
    <path d="M284,221 V587"/><path d="M288,556 H515"/></g>
    <rect x="242" y="381" width="82" height="32" rx="6" fill="#fff"/>
    <text x="283" y="403" font-size="17" text-anchor="middle" font-weight="bold" fill="#a33d0b">41 mm</text>
    <rect x="358" y="540" width="84" height="32" rx="6" fill="#fff"/>
    <text x="400" y="562" font-size="17" text-anchor="middle" font-weight="bold" fill="#a33d0b">26 mm</text>
    <g font-size="16" text-anchor="middle" font-weight="bold">
    <rect x="474" y="579" width="96" height="31" rx="6" fill="white"/><text x="522" y="601">벌림축</text>
    <rect x="253" y="176" width="60" height="26" rx="5" fill="#97411c"/><text x="283" y="195" fill="white">A</text>
    <rect x="253" y="607" width="60" height="26" rx="5" fill="#97411c"/><text x="283" y="626" fill="white">B</text></g></g>
    <g transform="translate(675 148)" font-size="17">
    <text font-size="20" font-weight="bold">A　고정대 P01의 윗받침</text>
    <rect y="17" width="26" height="15" rx="3" fill="#93b6ec"/><text x="40" y="31">고정 부분　 Y −26　 Z +37</text>
    <text y="91" font-size="20" font-weight="bold">B　회전 안장 P10의 아랫받침</text>
    <rect y="108" width="26" height="15" rx="3" fill="#6fc9b8"/><text x="40" y="122">회전 부분　 Y −26　 Z −4</text>
    <text y="187" font-size="20" font-weight="bold">추가할 부품의 예상 공간</text>
    <rect y="204" width="26" height="15" rx="3" fill="#ec9153"/><text x="40" y="218">스프링 외경과 지지 탭</text>
    <path d="M0 254H366" stroke="#cfd4db"/>
    <text y="291">외경 10.8 mm　·　초기 힘 31 N</text><text y="326">중립에서 보조 토크 0.806 N·m</text>
    <text y="361">−6° ~ +6°에서 38.26 ~ 43.70 mm</text>
    <rect y="399" width="373" height="123" rx="9" fill="#f9ede3"/>
    <g transform="translate(17 432)" fill="#8f411a"><text font-weight="bold">간섭을 확인한 개념안</text>
    <text y="32" font-size="16">평면 받침은 끝단에서 최대 0.53 mm 겹칩니다.</text>
    <text y="60" font-size="16">각도 보상 받침과 가이드 장공이 필요합니다.</text></g></g>
    <text x="32" y="726" font-size="15" fill="#566471">다리 모듈의 절단 형상 위에 후보 공간을 표시했습니다. 실제 코일이나 확정된 제작 치수는 포함하지 않습니다.</text>
    </svg>"""
if __name__=='__main__':
    (OUT/'spring-section.svg').write_text(section(),'utf8')

