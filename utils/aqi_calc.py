from utils.data_fetch import fail
import pandas as pd
aqi_data={
    "ihi":[50,100,200,300,400,500,700],
    "ilo":[0,51,101,201,301,401,501],
    "bphi2.5":[30,60,90,120,250,550,1000],
    "bplo2.5":[0,31,61,91,121,251,551],
    "bphipm10":[50,100,250,350,430,500,1000],
    "bplopm10":[0,51,101,251,351,431,501],
    "bphico":[1,2,10,17,34,50,1000],
    "bploco":[0,1.1,2.1,10.1,17.1,50.1,1000],
    "bphio3":[50,100,168,208,748,1000,10000],
    "bploo3":[0,51,101,169,209,749,10000],
    "bphino2":[40,80,180,280,400,600,10000],
    "bplono2":[0,41,81,181,281,401,10000],
    "bphiso2":[40,80,380,800,1600,2000,10000],
    "bploso2":[0,41,81,381,801,1601,10000],
    "bphinh3":[200,400,800,1200,1800,2000,10000],
    "bplonh3":[0,201,401,801,1201,1801,10000]
}
aqi_data=pd.DataFrame(aqi_data)
def aqi25(a,aqi_data):
    a = int(a + 0.5)
    row=aqi_data[(aqi_data["bplo2.5"] <= a) & (aqi_data["bphi2.5"] >= a)]
    if row.empty:
        return None
    row=row.iloc[0]
    ihi=row["ihi"]
    ilo=row["ilo"]
    bphi2_5=row["bphi2.5"]
    bplo2_5=row["bplo2.5"]
    aqi2_5=((ihi - ilo) / (bphi2_5 - bplo2_5)) * (a - bplo2_5) + ilo
    return aqi2_5
def aqi10(a,aqi_data):
    a = int(a + 0.5)
    row=aqi_data[(aqi_data["bplopm10"] <= a) & (aqi_data["bphipm10"] >= a)]

    if row.empty:
        return None
    row=row.iloc[0]
    ihi=row["ihi"]
    ilo=row["ilo"]
    bphi10=row["bphipm10"]
    bplo10=row["bplopm10"]
    aqi10=((ihi - ilo) / (bphi10 - bplo10)) * (a - bplo10) + ilo
    return aqi10


def compute_today_aqi(pm25, pm10):
    indices = (aqi25(pm25, aqi_data), aqi10(pm10, aqi_data))
    if None in indices:
        fail("Current PM reading outside supported range")
    return {"pm25": float(pm25), "pm10": float(pm10),
            "AQI": float(max(indices)), "type": "observed"}
