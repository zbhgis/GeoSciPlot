---
title: "Global Map Projections in Top Journals (Part 3) - Simple Implementation in Python"
date: "2026-03-04"
slug: "map-projection-python"
summary: "Previous articles introduced some map projections and their basic uses. This article explains how to implement it in code and adds some vectors and raster…"
---

# Global Map Projections in Top Journals (Part 3) - Simple Implementation in Python

# Preface

Previous articles introduced some map projections and their basic uses. This article explains how to implement it in code and adds some vectors and raster data for plotting. 

The complete code and data are open source; information on how to obtain them is provided at the end of the article. 

# Data source

Next, I'll introduce the data I'll use later, just for demonstration purposes, so I just picked a few randomly. Detailed data sources and processing methods are at the end of the article. There are two versions of point data: one for land sample point distribution, and one for ocean sample point distribution; Area data for continental boundaries; Raster data for land DEM and global DEM data. 

# Projection implementation

## Projection Contrast

First, use Cartopy's default base map to generate some simple maps and compare them to see the effect. 

The Spilhaus projection takes a longer time, roughly 2 minutes. 

Spilhaus and Orthographic projections The following are only the simplest versions; actual use will be adjusted and will be written separately later. 

projections.py

```Python
"""
-------------------------------------------------------------------------------
@Author         :  zbhgis
@Github         :  https://github.com/zbhgis
@Description    :  generate some map-projection plots
-------------------------------------------------------------------------------
"""

import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import time

# Timing
start_time = time.perf_counter()

# Set projection names and corresponding projections
projections = [
    ("Mercator", ccrs.Mercator()),
    ("Robinson", ccrs.Robinson()),
    ("EqualEarth", ccrs.EqualEarth()),
    ("GoodeHomolosine", ccrs.InterruptedGoodeHomolosine()),
    ("SpilhausAdams", ccrs.Spilhaus()),
    ("OrthographicNorth", ccrs.Orthographic(central_longitude=0, central_latitude=90)),
    ("OrthographicEquator", ccrs.Orthographic(central_longitude=0, central_latitude=0)),
    ("OrthographicSouth", ccrs.Orthographic(central_longitude=0, central_latitude=-90)),
]

# One image for each projection
for proj_name, proj in projections:
    fig = plt.figure(figsize=(10, 10))
    ax = fig.add_subplot(1, 1, 1, projection=proj)

    ax.set_global()
    ax.stock_img()
    ax.add_feature(
        cfeature.COASTLINE,
        linewidth=0.8,
        edgecolor="white",
        alpha=0.8,
    )

    ax.gridlines(
        draw_labels=True,
        linewidth=0.5,
        color="gray",
        linestyle="--",
        alpha=0.7,
    )

    ax.set_title(proj_name, fontsize=16, pad=10)

    print(proj_name)
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.savefig(f"./fig_res/world_maps_{proj_name}.png", dpi=100, bbox_inches="tight")
    plt.close(fig)

end_time = time.perf_counter()
print(end_time - start_time)
``` 

Print the result

```Plain
Mercator
Robinson
EqualEarth
GoodeHomolosine
SpilhausAdams
OrthographicNorth
OrthographicEquator
OrthographicSouth
159.37829679995775
``` 

Draw the result

Mercator

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202603050845328.png)

Robinson

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202603050844996.png)

EqualEarth

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202603050845413.png)

Goode

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202603050845443.png)

Spilhaus

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202603050846779.png)

OrthographicNorth

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202603050846967.png)

OrthographicEquator

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202603050844010.png)

OrthographicSouth

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202603050846456.png)

## Add data

Based on the above code, further data is added for mapping. First, global DEM data and color bands are added through the rasterio package, then boundary data is added, and finally sample point data are added separately (sample point data distribution and corresponding values have no actual meaning, for demonstration only). 

The code isn't very difficult, but adjusting the details is a bit troublesome. The following code doesn't consider the research style, just a simple sketch. Later, a separate series will be released to recreate the research map. 

Below is a compiled Python script, and at the end of the article, a Jupyter Notebook script is provided to help you understand the drawing process and ideas. 

By adjusting the ID in this line of code, you can draw the corresponding projection. Adjust as needed. The default is the Robinson projection. 

```Plain
proj_name, proj_obj = projections[1]
``` 

plot.py

```Python
"""
-------------------------------------------------------------------------------
@Author         :  zbhgis
@Github         :  https://github.com/zbhgis
@Description    :  add some vector and raster data on map-projection plots
-------------------------------------------------------------------------------
"""

import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import cartopy.io.shapereader as shpreader
import rasterio
import geopandas as gpd
from matplotlib.lines import Line2D
import numpy as np

plt.rcParams["font.family"] = "Arial"
boundary_shp = "./data_res/boundary.shp"
points_land_shp = "./data_res/points_land.shp"
points_ocean_shp = "./data_res/points_ocean.shp"
dem_tif = "./data_res/gebco_dem.tif"

fig = plt.figure(figsize=(14, 10), dpi=100)
projections = [
    ("Mercator", ccrs.Mercator()),
    ("Robinson", ccrs.Robinson()),
    ("EqualEarth", ccrs.EqualEarth()),
    ("GoodeHomolosine", ccrs.InterruptedGoodeHomolosine()),
    ("SpilhausAdams", ccrs.Spilhaus()),
    ("OrthographicNorth", ccrs.Orthographic(central_longitude=0, central_latitude=90)),
    ("OrthographicEquator", ccrs.Orthographic(central_longitude=0, central_latitude=0)),
    ("OrthographicSouth", ccrs.Orthographic(central_longitude=0, central_latitude=-90)),
]
proj_name, proj_obj = projections[1]
ax = fig.add_subplot(1, 1, 1, projection=proj_obj)

ax.set_global()
# Add DEM data
with rasterio.open(dem_tif) as src:
    dem_data = src.read(1, masked=True)
    left, bottom, right, top = src.bounds
    extent = [left, right, bottom, top]

    im = ax.imshow(
        dem_data,
        extent=extent,
        transform=ccrs.PlateCarree(),
        origin="upper",
        cmap="gist_earth",
        vmin=-6000,
        vmax=6000,
        alpha=0.8,
        interpolation="bilinear",
    )

# Add DEM color bar
cbar = fig.colorbar(
    im,
    ax=ax,
    orientation="horizontal",
    pad=0.04,
    aspect=40,
    shrink=0.6,
)
cbar.ax.tick_params(
    labelsize=16,
    labelcolor="black",
    length=4,
)
cbar.set_label("Elevation(m)", fontsize=18)

# Add vector boundary data
reader = shpreader.Reader(boundary_shp)
boundary_feature = cfeature.ShapelyFeature(
    reader.geometries(),
    ccrs.PlateCarree(),
    facecolor="none",
    edgecolor="#928F8F",
    linewidth=2.0,
    linestyle="-",
)
ax.add_feature(boundary_feature, zorder=10)

# Add land point data
gdf = gpd.read_file(points_land_shp)
lons = gdf.geometry.x
lats = gdf.geometry.y

# Generate colors for land point data
color_map_land = {
    1: "#E6F3FF",
    2: "#B3D9FF",
    3: "#80BFFF",
    4: "#4DA6FF",
    5: "#0066CC",
}
colors = [color_map_land.get(level, "gray") for level in gdf["level"]]

# Plot land point data
ax.scatter(
    lons,
    lats,
    s=100,
    c=colors,
    edgecolor="black",
    linewidth=0.8,
    alpha=0.9,
    transform=ccrs.PlateCarree(),
    zorder=10,
)

# Add legend for land points
legend_elements_land = [
    Line2D(
        [0],
        [0],
        marker="o",
        linestyle="none",
        label=f"Level {l}",
        markerfacecolor=color,        markersize=10,
        markeredgecolor="black",
    )
    for l, color in color_map_land.items()
]
legend_land = ax.legend(
    handles=legend_elements_land,
    loc="lower left",
    title="Level",
    title_fontsize=18,
    fontsize=16,
    frameon=True,
    edgecolor="black",
    facecolor="white",
    framealpha=0.95,
)
legend_land.set_zorder(15)
ax.add_artist(legend_land)

# Add ocean point data again using the same method
gdf = gpd.read_file(points_ocean_shp)
lons = gdf.geometry.x
lats = gdf.geometry.y

# Generate sizes for ocean point data
size_map_ocean = {
    1: 50,
    2: 100,
    3: 150,
    4: 200,
    5: 250,
}
sizes = [size_map_ocean.get(level, 0) for level in gdf["level"]]

# Plot ocean point data
ax.scatter(
    lons,
    lats,
    s=sizes,
    c="#9F9C9C",
    edgecolor="black",
    linewidth=0.8,
    alpha=0.9,
    transform=ccrs.PlateCarree(),
    zorder=10,
)

# Add legend for ocean points
legend_elements_ocean = [
    Line2D(
        [0],
        [0],
        marker="o",
        linestyle="none",
        label=f"Level {s}",
        markerfacecolor="#9F9C9C",
        markersize=np.sqrt(size),
        markeredgecolor="black",
    )
    for s, size in size_map_ocean.items()
]
legend_ocean = ax.legend(
    handles=legend_elements_ocean,
    loc="lower right",
    title="Level",
    title_fontsize=18,
    fontsize=16,
    frameon=True,
    edgecolor="black",
    facecolor="white",
    framealpha=0.95,
)
legend_ocean.set_zorder(15)

# Add latitude and longitude labels
gl = ax.gridlines(
    draw_labels=False,
    linewidth=0.5,
    color="gray",
    alpha=0.4,
    linestyle="--",
)

# Add chart title
ax.set_title(proj_name, fontsize=20, pad=10)

plt.tight_layout()
plt.savefig(
    f"./fig_res/gebco_dem_{proj_name}.png",
    dpi=100,
    bbox_inches="tight",
    facecolor="white",
)
print("ok")
``` 

Print the result

```Plain
ok
``` 

Draw the result

Mercator

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202603050847881.png)

Robinson

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202603050844387.png)

EqualEarth

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202603050847196.png)

GoodeHomolosine

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202603050847049.png)

Spilhaus

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202603050908447.png)

OrthographicNorth

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202603050844225.png)

OrthographicEquator

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202603050847244.png)

OrthographicSouth

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202603050847275.png)

# Data processing methods

Next are the sources of the data and detailed processing methods. If you're interested, just learn more. 

## Point Data

Point data come from the following two biodiversity studies: 

```Plain
Keck, F., Peller, T., Alther, R. et al. The global human impact on biodiversity. Nature 641, 395–400 (2025). https://doi.org/10.1038/s41586-025-08752-2
Carter, H.F., Bribiesca-Contreras, G. & Williams, S.T. Deep-sea-floor diversity in Asteroidea is shaped by competing processes across different latitudes and oceans. Nat Ecol Evol 9, 1910–1923 (2025). https://doi.org/10.1038/s41559-025-02808-2
``` 

All data is available at the following URL: 

https://github.com/fkeck/metabeta/tree/main 

https://data.nhm.ac.uk/dataset/global-asteroidea-occurrence-data 

After downloading the literature data.json and the Global Asteroidea Occurrence Dataset.json, the following Python code will simplify the data to 100 entries each, convert them to shp format, retain coordinate fields, and create a new random level field (for color matching). 

json2shp.py

```Python
"""
-------------------------------------------------------------------------------
@Author         :  zbhgis
@Github         :  https://github.com/zbhgis
@Description    :  convert json to shapefile
-------------------------------------------------------------------------------
"""

import json
import random
import pandas as pd
import geopandas as gpd
from shapely.geometry import Point

def json2shp(
    json_path,
    output_shp_path,
    keep_count=100,
    lon_field="Longitude",
    lat_field="Latitude",
    crs="EPSG:4326",
):
    # Open data
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Data sampling
    sampled_data = random.sample(data, keep_count)
    df = pd.DataFrame(sampled_data)
    df = df[[lon_field, lat_field]]

    # Rename fields
    df = df.rename(columns={lon_field: "lon", lat_field: "lat"})
    df["lon"] = pd.to_numeric(df["lon"], errors="coerce")
    df["lat"] = pd.to_numeric(df["lat"], errors="coerce")

    # Color field
    df["level"] = [random.randint(1, 5) for _ in range(len(df))]

    # Generate gdf
    geometry = [Point(xy) for xy in zip(df["lon"], df["lat"])]
    gdf = gpd.GeoDataFrame(
        df.drop(columns=["lon", "lat"]),
        geometry=geometry,
        crs=crs,
    )

    gdf.to_file(output_shp_path, encoding="utf-8")

if __name__ == "__main__":
    json_file = "./data_origin/data.json"
    shp_file = "./data_res/points_land.shp"

    json2shp(
        json_path=json_file,
        output_shp_path=shp_file,
        keep_count=100,
        lon_field="Longitude",
        lat_field="Latitude",
        crs="EPSG:4326",
    )

    json_file = "./data_origin/resource.json"
    shp_file = "./data_res/points_ocean.shp"

    json2shp(
        json_path=json_file,
        output_shp_path=shp_file,
        keep_count=100,
        lon_field="Long",
        lat_field="Lat",
        crs="EPSG:4326",
    )

    print("OK")
``` 

Print the result

```Plain
OK
``` 

## Surface data

The polygon data is a continent boundary vector data downloaded online a long time ago. The data is checked using the following Python code. 

check_shp.py

```Python
"""
-------------------------------------------------------------------------------
@Author         :  zbhgis
@Github         :  https://github.com/zbhgis
@Description    :  check and copy shapefile
-------------------------------------------------------------------------------
"""

import geopandas as gpd
import os
import shutil

def check_file(shp_path):
    gdf = gpd.read_file(shp_path)
    if gdf.crs is None:
        print("Undefined coordinate system")
    elif gdf.crs.to_epsg() == 4326:
        print("EPSG:4326")
    elif gdf.crs.to_epsg() is not None:
        print(f"EPSG:{gdf.crs.to_epsg()}")

def copy_shapefile(shp_path, output_folder, new_base_name):
    base_dir = os.path.dirname(shp_path)
    base_name = os.path.splitext(os.path.basename(shp_path))[0]
    extensions = [".shp", ".shx", ".dbf", ".prj", ".cpg", ".sbn", ".sbx", ".shp.xml"]

    copied = 0
    for ext in extensions:
        src_file = os.path.join(base_dir, base_name + ext)
        if os.path.exists(src_file):
            dst_file = os.path.join(output_folder, new_base_name + ext)
            shutil.copy2(src_file, dst_file)
            copied += 1

    if copied > 0:
        print(f"Successfully copied")
    else:
        print("Copy failed")

if __name__ == "__main__":
    shp = "./data_origin/continent.shp"
    target_folder = "./data_res"
    check_file(shp)
    copy_shapefile(shp, target_folder, "boundary")
```

Print the result

```Plain
EPSG:4326
Copied successfully
```

## Raster Data

Raster data are DEM data downloaded via GEE, resampled to 10km resolution via the following JS code, and downloaded locally. 

Land DEM download

Data Introduction: https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_DEM_GLO30 

cop_download.js

```JavaScript
var dataset = ee.ImageCollection("COPERNICUS/DEM/GLO30");
var elevation = dataset.select("DEM").mosaic();
var elevationVis = {
  min: 0.0,
  max: 1000.0,
  palette: ["0000ff", "00ffff", "ffff00", "ff0000", "ffffff"],
};
Map.setCenter(-6.746, 46.529, 4);
Map.addLayer(elevation, elevationVis, "DEM");
Export.image.toDrive({
  crs: "EPSG:4326",
  image: elevation,
  description: "WORLD_Elevation",
  scale: 10000,
  maxPixels: 1e13,
});
``` 

Global DEM downloads

Data Introduction: https://gee-community-catalog.org/projects/gebco/

gebco_download.js

```JavaScript
var dataset = ee.ImageCollection(
  "projects/sat-io/open-datasets/gebco/gebco_grid",
);
var elevation = dataset.select("b1").mosaic();
var elevationVis = {
  min: -7000.0,
  max: 5000.0,
  palette: ["0000ff", "00ffff", "ffff00", "ff0000", "ffffff"],
};
Map.setCenter(-37.62, 25.8, 2);
Map.addLayer(elevation, elevationVis, "b1");

Export.image.toDrive({
  crs: "EPSG:4326",
  image: elevation,
  description: "GEBCO_Elevation",
  scale: 10000,
  maxPixels: 1e13,
});
```

# In Conclusion

The complete code and related data files will be open-sourced in the following GitHub repository. If it helps, please give it a star, much appreciated.

https://github.com/zbhgis/Projects

Alternatively, you can get the Baidu Netdisk link by replying with the keyword '**Code Access**' in the WeChat public account backend, and then find the corresponding folder by name (the Baidu Netdisk link may take a few days to sync).

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202603050844510.jpeg)

The code uses many relative paths; it is recommended to download the entire folder when obtaining it.

The next article in this series will further supplement Spilhaus and Orthographic projection drawing.

If you have any questions, feel free to add my personal WeChat to communicate.
