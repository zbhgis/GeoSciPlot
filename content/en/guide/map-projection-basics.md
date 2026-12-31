---
title: "Global Map Projections in Top Journals (Part 1) - Common Projections"
date: "2026-03-02"
slug: "map-projection-basics"
summary: "I spent some time organizing several world map projections and their code reproductions, as well as the corresponding maps in top journals. This article…"
---

# Global Map Projections in Top Journals (Part 1) - Common Projections

# Preface

I spent some time organizing several world map projections and their code reproductions, as well as the corresponding maps in top journals. This article first briefly introduces the differences, features, drawing references, and respective uses of commonly used map projections.

# Differences in Map Projections

The following are the main differences among commonly used map projections:

**Similarities and Differences between Cylindrical and Pseudocylindrical Projections:**

Cylindrical projections have all meridians as straight and parallel lines, forming a rectangular map grid, causing extreme distortion at high latitudes, such as Mercator and Behrmann;

Pseudocylindrical projections have all meridians except the central one as symmetrical curved lines, with more uniform and natural overall deformation, forming an elliptical or smooth barrel shape, such as Robinson and Mollweide.

**Differences among Conformal, Equal-Area, and Compromise Projections:**

Conformal projections retain local angles and shapes accurately but sacrifice area, leading to severe exaggeration at high latitudes, such as Mercator;

Equal-Area projections preserve relative area proportions correctly but are not very accurate in shape, such as Equal Earth;

Compromise projections seek a balance between area, shape, and angle to minimize overall distortion, without perfectly preserving any single property, but they look the most natural, such as Robinson.

# Summary of Common Map Projections

Map projections like Mercator and Hammer are just abbreviated names for a type of projection. They can have many derived projections based on their own projection principles. For example, the Mercator projection is a standard cylindrical conformal projection, with derived projections such as Web Mercator (e.g., tile maps on web pages) and Transverse Mercator (e.g., UTM zoning system). The specific differences between projections can be checked and compared on the following websites or by directly asking AI large models.

https://map-projections.net/projections-list.php

Next is a summary of seven commonly used global map projections (no objective data statistics were conducted, it is based only on experience and partial search results).

| Name                                                   | Type            | Property | Main Features                                                  |
| ------------------------------------------------------ | --------------- | -------- | -------------------------------------------------------------- |
| Mercator / Mercator Cylindrical                        | Cylindrical     | Conformal | Preserves angles/shapes accurately, classic for navigation; but high latitude areas are seriously exaggerated |
| Robinson / Robinson Pseudocylindrical                  | Pseudocylindrical | Compromise | Visually balanced, makes trade-offs between area and shape     |
| Equal Earth / Equal Earth Equal-Area Pseudocylindrical | Pseudocylindrical | Equal-Area | Shapes similar to Robinson but strictly equal-area, aesthetically pleasing and accurate in area |
| Mollweide / Mollweide Equal-Area                       | Pseudocylindrical (elliptical) | Equal-Area | Elliptical (2:1 axis ratio), compresses polar regions, area accurate |
| Eckert IV / Eckert IV Equal-Area Pseudocylindrical     | Pseudocylindrical | Equal-Area | Side meridians are semicircular, smooth corners, area accurate |
| Behrmann / Behrmann Equal-Area Cylindrical             | Cylindrical     | Equal-Area | Standard parallels ±30°, compresses polar regions, area accurate |
| Hammer / Hammer Equal-Area / Hammer-Aitoff             | Pseudocylindrical (elliptical) | Equal-Area | Similar to Mollweide but rounder, accurately represents area; suitable for small-scale world maps, distortion fairly even |

# Reference of Top Journal Map Projections

Compiled some examples of map representations in Nature and Science series journals (mainly Nature series) for reference.

## Mercator

**Example 1**

Journal: Nature Ecology & Evolution

Source: https://doi.org/10.1038/s41559-025-02955-6

Image:

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202602280835474.png)

**Example 2**

Journal: Nature

Source: https://doi.org/10.1038/s41586-022-05413-6

Image:

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202602280835278.png)

## Robinson

**Example 1**

Journal: Nature Communications

Source: https://doi.org/10.1038/s41467-023-37027-5

Image:

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202602280835579.png)

**Example 2**

Journal: Nature Ecology & Evolution

Source: https://doi.org/10.1038/s41559-023-02071-3

Image:

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202602280835364.png)

## Equal Earth

**Example 1**

Journal: Nature Communications

Source: https://doi.org/10.1038/s41467-025-57054-8

Image:

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202602280835037.png)

**Example 1**

Journal: Nature Communications

Source: https://doi.org/10.1038/s41467-025-64449-0

Image:

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202602280833218.png)

## Mollweide

**Example 1**

Journal: Nature

Source: https://doi.org/10.1038/s41586-021-03371-z

Image:

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202602280833043.png)

**Example 2**

Journal: Nature Climate Change

Source: https://doi.org/10.1038/s41558-025-02498-5

Image:

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202602280836357.png)

## Eckert IV

**Example 1**

Journal: Nature Climate Change

Source: https://doi.org/10.1038/s41558-025-02337-7

Image:

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202602280833247.png)

**Example 2**

Journal: Nature Ecology & Evolution

Source: https://doi.org/10.1038/s41559-024-02599-y

Image:

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202602280836166.png)

## Behrmann

**Example 1**

Journal: Nature Communications

Source: https://doi.org/10.1038/s41467-021-27186-8

Image:

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202602280836784.png)

**Example 2**

Journal: Nature Ecology & Evolution

Source: https://doi.org/10.1038/s41559-024-02450-4

Image:

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202602280836432.png)

## Hammer

**Example 1**

Journal: Nature Climate Change

Source: https://doi.org/10.1038/nclimate2554

Image:

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202602280833484.png)

**Example 2**

Journal: Nature Astronomy

Source: https://doi.org/10.1038/s41550-023-02130-6

Image:

![img](https://cdn.jsdelivr.net/gh/zbhgis/BlogImg@main/blog/202602280833624.png)

# Uses of Different Projections

These projections can generally be used when displaying sample points, but the Robinson compromise projection is visually the most harmonious, so it is mainly used to display research areas or sampling points. When processing global data, projections may cause the area of the same region in the data to vary significantly, so for data processing, equal-area projections like Equal Earth and Mollweide are mainly used to reduce bias. As for which equal-area projection to choose specifically, the author believes there is not much difference. Often, the choice depends on the data projection at hand. The Hammer projection seems to be more commonly used in astronomy, so it is included as well.

# In Conclusion

The "Top Journal Global Map Projections" series will update with 4–8 articles, mainly covering basic introductions to different map projections, drawing references, and implementation methods.

The next article will introduce some special global map projections.
