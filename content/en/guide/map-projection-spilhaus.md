---
title: "Global Map Projections in Top Journals (IV) - Spilhaus Projection Python Implementation"
date: "2026-03-05"
slug: "map-projection-spilhaus"
summary: "Previous articles introduced some simple Python implementations of map projections. This article will further supplement the Spilhaus projection to help…"
---

# Global Map Projections in Top Journals (IV) - Spilhaus Projection Python Implementation

# Preface

Previous articles introduced some simple Python implementations of map projections. This article will further supplement the Spilhaus projection to help everyone draw the expected map projection effect.

All complete code and data are open source. See the end of the article for how to obtain them.

# Spilhaus Projection

## What is the Spilhaus Projection

The following image source: https://doi.org/10.1126/sciadv.ady6314

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202603090835929.png)

## Coastlines of the Spilhaus Projection

When directly drawing the Spilhaus projection, the coastlines are not obvious, making it difficult to highlight the ocean areas. Therefore, you can directly use the land-sea boundary data provided by Natural Earth, and set the land part to white or transparent (or you can also add vector data yourself).

Compared to the previous result, the ocean part in this code is much more prominent.

spilhaus.py

```Python
"""
-------------------------------------------------------------------------------
@Author         :  zbhgis
@Github         :  https://github.com/zbhgis
@Description    :  spilhaus without basemap
-------------------------------------------------------------------------------
"""

import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature


fig = plt.figure(figsize=(10, 10), dpi=100)
ax = fig.add_subplot(1, 1, 1, projection=ccrs.Spilhaus())
ax.set_global()
ax.add_feature(cfeature.OCEAN, facecolor="#1f77b4", zorder=0)
ax.add_feature(cfeature.LAND, facecolor="none", edgecolor="none", zorder=1)
ax.coastlines(resolution="50m", color="black")
ax.gridlines(draw_labels=True, linestyle="--")

title = "spilhaus_nobasemap"
plt.title(title)
plt.savefig(
    f"./fig_res/{title}.png",
    dpi=100,
    bbox_inches="tight",
)
print("ok")

```

Print result

```Plain
ok
```

Drawing result

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202603090835677.png)

## Ocean Base Map of the Spilhaus Projection

In the Spilhaus projection, the ocean part is the main body, and the base map is generally in shades of blue or blue gradients. Besides filling with blue as in the above code, you can also use custom maps or data as the ocean base map.

In the code, DEM data is used as an example. Based on the above code, it is improved by setting a custom blue gradient to render DEM data as the ocean base map. The logic for adding data is similar to the previous code.

spilhaus2.py

```Python
"""
-------------------------------------------------------------------------------
@Author         :  zbhgis
@Github         :  https://github.com/zbhgis
@Description    :  spilhaus with gradient blue basemap
-------------------------------------------------------------------------------
"""

import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import rasterio
import matplotlib.colors as mcolors

plt.rcParams["font.family"] = "Arial"
dem_tif = "./data_res/gebco_dem.tif"
fig = plt.figure(figsize=(10, 10), dpi=100)
ax = fig.add_subplot(1, 1, 1, projection=ccrs.Spilhaus())
ax.set_global()
ax.add_feature(cfeature.LAND, facecolor="white", edgecolor="none", zorder=1)
ax.coastlines(resolution="50m", color="black")
ax.gridlines(draw_labels=True, linestyle="--")

# Custom color band
ocean_colors = [
    "#f4fdfe",
    "#c4edfa",
    "#94dff6",
    "#63cbee",
    "#4a91cb",
    "#2f56a9",
    "#17208b",
    "#0a017a",
    "#0b007a",
    "#0c075f",
]
custom_cmap = mcolors.LinearSegmentedColormap.from_list(
    "custom_ocean", ocean_colors, N=256
)

with rasterio.open(dem_tif) as src:
    dem_data = src.read(1, masked=True)
    dem_data = -dem_data
    left, bottom, right, top = src.bounds
    extent = [left, right, bottom, top]

    im = ax.imshow(
        dem_data,
        extent=extent,
        transform=ccrs.PlateCarree(),
        origin="upper",
        cmap=custom_cmap,
        vmin=0,
        vmax=8000,
        alpha=0.8,
        interpolation="bilinear",
        zorder=0,
    )

# Add DEM color bar
cbar = fig.colorbar(
    im,
    ax=ax,
    orientation="horizontal",
    pad=0.04,
    aspect=40,
    shrink=0.6,
    extend="max",
)
cbar.set_ticks([0, 2000, 4000, 6000, 8000])
cbar.set_ticklabels(["0", "2", "4", "6", "8"])
cbar.ax.tick_params(
    labelsize=16,
    labelcolor="black",
    length=0,
)
cbar.set_label("Depth (km)", fontsize=18)

# Add title and save
title = "spilhaus_dem"
plt.title(title, fontsize=20)
plt.savefig(
    f"./fig_res/{title}.png",
    dpi=100,
    bbox_inches="tight",
)
print("ok")

```

Print result

```Plain
ok
```

Drawing result

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202603090835940.png)

# Conclusion

The complete code and related data files will be open-sourced in the following GitHub repository. If it helps, feel free to give a star, much appreciated.

https://github.com/zbhgis/Projects

Or reply with the keyword '**Code Access**' in the WeChat public account backend to get the Baidu Netdisk link. Just find the corresponding folder by name (the Baidu Netdisk link may take a few days to sync).

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202603090835620.jpeg)

The code uses many relative paths, so it is recommended to download the entire folder when obtaining the files.

The next article in this series will further supplement the drawing of the Orthographic projection.

If you have any questions, feel free to add my personal WeChat to communicate.
