import streamlit as st
import folium
from streamlit_folium import st_folium
import numpy as np
import random

# [1] 상수 및 초기화
st.set_page_config(page_title="GCT 6.3 Final", layout="wide")
MAINLAND = [[38.6, 128.4], [37.5, 129.2], [36.5, 129.4], [36.0, 129.6], [35.1, 129.2], [34.9, 128.7], [34.7, 128.0], [34.4, 127.0], [34.3, 126.3], [35.0, 126.2], [36.0, 126.5], [36.8, 126.1], [37.4, 126.4], [37.8, 126.6], [38.3, 126.8], [38.4, 128.0]]
C_LAT, C_LON = np.mean(MAINLAND, axis=0)

for k, v in {'origin': [36.1296, 128.3298], 'dice': [1,1,1,1], 'route': None, 'last_click': None}.items():
    if k not in st.session_state: st.session_state[k] = v

# [2] 내륙 판정 (Ray Casting)
def is_in(lat, lon):
    inside = False
    for i in range(len(MAINLAND)):
        p1, p2 = MAINLAND[i], MAINLAND[(i+1)%len(MAINLAND)]
        if (p1[0] > lat) != (p2[0] > lat) and lon < (p2[1]-p1[1])*(lat-p1[0])/(p2[0]-p1[0]) + p1[1]:
            inside = not inside
    return inside

# [3] 경로 계산 로직 (벡터 수축 강화)
def calc_route():
    o_lat, o_lon = st.session_state.origin
    d, sc = st.session_state.dice, st.session_state.get('sc', 55)
    
    # 지리적 가중치 연산
    dist = np.sqrt((o_lat-C_LAT)**2 + (o_lon-C_LON)**2)
    bias = np.clip((dist-0.6)/1.8, 0, 0.9)
    mag = (0.8 + d[0]*0.35) * (1 + dist*0.35)
    target = np.arctan2(C_LAT-o_lat, C_LON-o_lon)
    phase = (1-bias)*((d[1]/6)*2*np.pi) + bias*(target/2)
    
    # 복소수 벡터 생성
    z1 = complex(mag*np.cos(phase), mag*np.sin(phase))
    z2 = (z1**2) * np.exp(1j*(d[2]-3.5)*0.45) * (1 + d[3]*0.05)
    
    l_p, n_p = 1/111, 1/(111*np.cos(np.radians(o_lat)))
    
    # 경유지(z1) 보정
    p1 = [o_lat + z1.imag*sc*l_p, o_lon + z1.real*sc*n_p]
    if not is_in(*p1):
        while True:
            p1 = [random.uniform(34.5, 38.0), random.uniform(126.5, 129.0)]
            if is_in(*p1): break
            
    # 목적지(z2) 벡터 프로젝션 (방향 유지, 크기만 축소)
    curr_z2 = z2
    f_lat, f_lon = o_lat + curr_z2.imag*sc*l_p, o_lon + curr_z2.real*sc*n_p
    
    for _ in range(50): # 충분한 반복으로 정밀도 확보
        if is_in(f_lat, f_lon): break
        curr_z2 *= 0.92 # 벡터 크기를 8%씩 선형 축소
        f_lat, f_lon = o_lat + curr_z2.imag*sc*l_p, o_lon + curr_z2.real*sc*n_p
    
    # 끝내 바다라면 출발지로 회귀 (안전 장치)
    if not is_in(f_lat, f_lon): f_lat, f_lon = o_lat, o_lon
        
    st.session_state.route = [[o_lat, o_lon], p1, [f_lat, f_lon]]

# [4] 메인 컨트롤 및 UI
with st.sidebar:
    st.header("⚙️ GCT Engine")
    sel = st.toggle("📍 위치 변경 모드")
    st.slider("거리 스케일", 30, 120, 55, key='sc', on_change=calc_route)
    if st.button("🎲 주사위 굴리기", use_container_width=True):
        st.session_state.dice = [random.randint(1,6) for _ in range(4)]
        calc_route()
    if st.button("🏠 리셋"):
        st.session_state.origin, st.session_state.dice = [36.1296, 128.3298], [1,1,1,1]
        calc_route(); st.rerun()

if not st.session_state.route: calc_route()

# UI 출력
cols = st.columns(4)
icons = ["", "⚀", "⚁", "⚂", "⚃", "⚄", "⚅"]
for i, lab in enumerate(["Power", "Angle", "Curve", "Rand"]):
    cols[i].markdown(f"<div style='text-align:center'><b>{lab}</b><br><span style='font-size:40px'>{icons[st.session_state.dice[i]]}</span></div>", unsafe_allow_html=True)

m = folium.Map(location=st.session_state.origin, zoom_start=8, tiles='cartodbpositron')
folium.Polygon(MAINLAND, color="#555", fill=True, fill_opacity=0.02).add_to(m)
folium.PolyLine(st.session_state.route, color="#1a237e", weight=5).add_to(m)
for i, p in enumerate(st.session_state.route):
    folium.Marker(p, icon=folium.Icon(color=["gray","blue","red"][i])).add_to(m)

res = st_folium(m, width=1200, height=600, key="map")

# [5] 클릭 이벤트 가드
if sel and res and res.get("last_clicked"):
    if res["last_clicked"] != st.session_state.last_click:
        st.session_state.last_click = res["last_clicked"]
        st.session_state.origin = [res["last_clicked"]["lat"], res["last_clicked"]["lng"]]
        calc_route(); st.rerun()