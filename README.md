# Climate-NetCDF-Spatial-Map-Generator-Python-Cartopy-
## Overview

This project provides a Python-based workflow for reading, processing, and visualizing gridded NetCDF climate datasets over Kenya.

The script enables interactive selection of variables and dates and produces spatial maps clipped to the Kenyan region using Cartopy.

The tool is designed for exploratory climate data analysis and regional visualization of atmospheric or oceanic variables.

## Objectives

Load and inspect gridded NetCDF datasets

Extract a selected climate variable

Subset data by date

Clip data spatially to Kenya

Generate publication-ready spatial maps

Save outputs automatically as PNG files

## Study Region

Kenya bounding box used for clipping:

Latitude: -5° to 5°

Longitude: 33°E to 42°E

Projection: PlateCarree (WGS84)

## Methodology

1. Dataset Loading
The script loads a NetCDF file provided via command-line argument using xarray.

2. Variable Selection
Available data variables are listed, and the user selects one interactively.

3. Temporal Subsetting

The script detects a time dimension automatically.

The user specifies a date in yyyy-mm-dd format.

If multiple timesteps exist for the selected date, the script computes the daily mean.

4. Spatial Processing

If data are already gridded (latitude × longitude), they are used directly.

If flattened, the script reshapes the dataset into a 2D grid.

Data are clipped to the Kenya bounding box.

6. Visualization

Spatial maps are generated using Cartopy.

Coastlines and national borders are overlaid.

A colorbar is added for interpretability.

Output is saved as a high-resolution PNG image.

## Dependencies

Python 3.x

xarray

pandas

matplotlib

cartopy

netCDF4

Install using:

</> pip install xarray pandas matplotlib cartopy netCDF4

## Usage

Run from the command line:

</> python spatial.py yourfile.nc

Example:

</> python spatial.py data_stream-enda_stepType-instant.nc

The script will prompt:

Variable selection

Date selection (yyyy-mm-dd)

Output is saved as:

variable_YYYY-MM-DD_spatial_map.png
