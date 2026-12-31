---
title: "Global Map Projections in Top Journals (5) - Orthographic Projection Python Implementation"
date: "2026-03-06"
slug: "map-projection-orthographic"
summary: "The previous article introduced the supplement to Spilhaus map projection; this article will further enhance Orthographic projection to help you achieve the…"
---

# Global Map Projections in Top Journals (5) - Orthographic Projection Python Implementation

# Preface

The previous article introduced the supplement to Spilhaus map projection; this article will further enhance Orthographic projection to help you achieve the expected map projection effect. 

The complete code and data are open source; information on how to obtain them is provided at the end of the article. 

# Orthographic projection

## What is Orthographic Projection?

Orthographic projection is a type of azimuthal perspective projection where the center of the projection is located at infinity from the Earth, causing all projected rays to be parallel to each other. This is equivalent to a parallel light source illuminating the Earth's surface from infinity to the tangent plane (usually the plane tangent to the sphere). In modern times, orthographic projection is mainly used to simulate realistic visual effects from satellite or space perspectives, as well as for polar/regional thematic displays. 

Reference: https://en.wikipedia.org/wiki/Orthographic_map_projection 

Image source: https://doi.org/10.1038/s41561-025-01894-y 

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg2@main/blog/202610111605541.png)

## Different Orthographic Projections

Implementation is relatively simple: adjustment is made using built-in parameters of central longitude, central latitude, and azimuth. By following the code, you can see orthographic maps under different parameters, suitable for polar, intercontinental, or national-scale research. 

orthographic.py

```Python
"""
-------------------------------------------------------------------------------
@Author         :  zbhgis
@Github         :  https://github.com/zbhgis
@Description    :  different views of orthographic projection
-------------------------------------------------------------------------------
"""

import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature

# Set projection names and corresponding projections
projections = [
    ("orthographic (0, 0, 0)", ccrs.Orthographic()),
    ("orthographic (100, 40, 0)", ccrs.Orthographic(100, 40, 0)),
    ("orthographic (-100, 40, 0)", ccrs.Orthographic(-100, 40, 0)),
    ("orthographic (100, 40, 45)", ccrs.Orthographic(100, 40, 45)),
    ("orthographic (100, 40, 90)", ccrs.Orthographic(100, 40, 90)),
    ("orthographic (0, 90, 0)", ccrs.Orthographic(0, 90, 0)),
    ("orthographic (0, 90, 180)", ccrs.Orthographic(0, 90, 180)),
]

# One image for each projection
for proj_name, proj in projections:
    fig = plt.figure(figsize=(10, 10))
    ax = fig.add_subplot(1, 1, 1, projection=proj)
    ax.add_feature(cfeature.OCEAN, facecolor="#1f77b4", zorder=0)
    ax.add_feature(cfeature.LAND, facecolor="none", edgecolor="none", zorder=1)
    ax.coastlines(resolution="50m", color="black")
    ax.gridlines(draw_labels=True, linestyle="--")
    ax.set_title(proj_name, fontsize=16, pad=10)

    print(proj_name)
    plt.savefig(
        f"./fig_res/{proj_name}.png",
        dpi=100,
        bbox_inches="tight",
    )
    plt.close(fig)

```

Print the result

```Plain
orthographic (0, 0, 0)
orthographic (100, 40, 0)
orthographic (-100, 40, 0)
orthographic (100, 40, 45)
orthographic (100, 40, 90)
orthographic (0, 90, 0)
orthographic (0, 90, 90)
orthographic (0, 90, 180)
``` 

Draw the result

**Orthographic()** 

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg2@main/blog/202610111606864.png)

**Orthographic(100, 40, 0)** 

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg2@main/blog/202610111606648.png)

**Orthographic(-100, 40, 0)** 

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202603090850560.png)

**Orthographic(100, 40, 45)** 

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg2@main/blog/202610111607159.png)

**Orthographic(100, 40, 90)** 

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202603090850510.png)

**Orthographic(0, 90, 0)** 

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202603090850904.png)

**Orthographic(0, 90, 180)** 

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg2@main/blog/202610111607863.png)

## Orthographic Projection Range Settings

When mapping the Northern Hemisphere, tropical regions are not the main focus; it is necessary to highlight polar or temperate regions, so parts north or south of a certain latitude are often cut out during drawing. 

The code uses the Arctic region as an example, setting ranges of 20°, 40°, and 60°. The core part is the code between set_extent() and set_boundary(). By drawing a circle, you can cut out the required part. 

orthographic2.py

```Python
"""
-------------------------------------------------------------------------------
@Author         :  zbhgis
@Github         :  https://github.com/zbhgis
@Description    :  different extents of orthographic projection
-------------------------------------------------------------------------------
"""

import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import numpy as np
import matplotlib.path as mpath
import matplotlib.ticker as mticker

extents = [60, 40, 20]

# One image per projection
for extent in extents:
    proj_name, proj = ("orthographic (0, 90, 0)", ccrs.Orthographic(0, 90, 0))
    fig = plt.figure(figsize=(10, 10))
    ax = fig.add_subplot(1, 1, 1, projection=proj)

    ax.set_extent([-180, 180, extent, 90], crs=ccrs.PlateCarree())
    theta = np.linspace(0, 2 * np.pi, 100)
    center = (0.5, 0.5)
    radius = 0.5
    vertices = np.column_stack(
        [center[0] + radius * np.cos(theta), center[1] + radius * np.sin(theta)]
    )
    circle_path = mpath.Path(vertices)
    ax.set_boundary(circle_path, transform=ax.transAxes)

    ax.add_feature(cfeature.OCEAN, facecolor="#1f77b4", zorder=0)
    ax.add_feature(cfeature.LAND, facecolor="none", edgecolor="none", zorder=1)
    ax.coastlines(resolution="50m", color="black")
    gl = ax.gridlines(
        draw_labels=True,
        linestyle="--",
        alpha=0.5,
        linewidth=0.8,
    )
    gl.xlocator = mticker.MultipleLocator(20)
    gl.ylocator = mticker.MultipleLocator(20)
    ax.set_title(proj_name, fontsize=16, pad=10)

    print(proj_name)
    plt.savefig(
        f"./fig_res/{proj_name}_{extent}.png",
        dpi=100,
        bbox_inches="tight",
    )
    plt.close(fig)

``` 

Print the result

```Plain
orthographic (0, 90, 0)
orthographic (0, 90, 0)
orthographic (0, 90, 0)
``` 

Draw the result

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg2@main/blog/202610111608995.png)

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg2@main/blog/202610111608788.png)

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg2@main/blog/202610111608248.png)

# Final thoughts

# Final thoughts

The complete code and related data files will be open-sourced in the following GitHub repository. If you find helpful, please give a star rating—much appreciated. 

https://github.com/zbhgis/Projects 

Alternatively, reply with the keyword "**Code Get**" in the WeChat official account backend to get the Baidu Netdisk link, then find the folder with the corresponding name (the Baidu Netdisk link may only sync after a few days). 

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg2@main/blog/202610111608941.jpeg)

The code uses many relative paths, so it's recommended to download the full folder when retrieving it. 

If you have any questions, feel free to add us on personal WeChat for discussion.
