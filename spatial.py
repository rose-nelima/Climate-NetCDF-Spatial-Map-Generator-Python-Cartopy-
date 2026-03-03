import xarray as xr
import pandas as pd
import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import sys

# ------------------------------
# 1. Open dataset
# ------------------------------
if len(sys.argv) < 2:
    print("Usage: python spatial_map_nc.py yourfile.nc")
    sys.exit(1)

filename = sys.argv[1]
ds = xr.open_dataset(filename, engine="netcdf4")

# ------------------------------
# 2. List available variables
# ------------------------------
vars_available = [v for v in ds.data_vars if v not in ['number','expver']]
print("Available variables:")
for i,v in enumerate(vars_available):
    print(f"{i}: {v}")

choice = int(input("Select variable number: "))
var = vars_available[choice]

# ------------------------------
# 3. Detect time dimension
# ------------------------------
time_dim = None
for d in ds[var].dims:
    if 'time' in d.lower() or 'valid' in d.lower():
        time_dim = d
        break

# convert time to datetime if needed
if time_dim:
    ds[time_dim] = pd.to_datetime(ds[time_dim].values)

# ------------------------------
# 4. Select date (ignore hours)
# ------------------------------
dates_only = ds[time_dim].dt.floor('D') if time_dim else None

date_input = input("Enter date to plot (yyyy-mm-dd): ")
date_selected = pd.to_datetime(date_input)

if time_dim:
    # select all timesteps for the selected date
    times_to_plot = ds[time_dim][dates_only == date_selected]
    if len(times_to_plot) == 0:
        print("No data available for this date")
        sys.exit(1)
    
    # select and average if multiple times
    data_selected = ds[var].sel({time_dim: times_to_plot}).mean(dim=time_dim)
    print(f"DEBUG: Data selected shape: {data_selected.shape}, dtype: {data_selected.dtype}")
    print(f"DEBUG: Valid data points: {data_selected.count().values}")
else:
    data_selected = ds[var]

# ------------------------------
# 5. Pivot if necessary (flattened lat/lon)
# ------------------------------
if 'latitude' in data_selected.dims and 'longitude' in data_selected.dims:
    # already gridded, nothing to do
    grid = data_selected
    print(f"DEBUG: Data is already gridded. Shape: {grid.shape}")
else:
    # for fully flattened datasets: convert to pandas then pivot
    print(f"DEBUG: Data needs pivoting. Dims: {data_selected.dims}")
    df = data_selected.to_dataframe().reset_index()
    print(f"DEBUG: DataFrame shape after to_dataframe: {df.shape}")
    print(f"DEBUG: DataFrame columns: {df.columns.tolist()}")
    print(f"DEBUG: Non-null values in {var}: {df[var].notna().sum()}")
    
    if df[var].notna().sum() == 0:
        print(f"ERROR: No valid data found for {var}")
        sys.exit(1)
    
    df_day = df.groupby(['latitude','longitude'])[var].mean().reset_index()
    grid = df_day.pivot(index='latitude', columns='longitude', values=var)
    print(f"DEBUG: Grid shape after pivot: {grid.shape}")
    print(f"DEBUG: Non-null values in grid: {grid.notna().sum().sum()}")

# ------------------------------
# 6. Clip to Kenya (if data falls outside bounds)
# ------------------------------
lat_name = 'latitude' if 'latitude' in grid.dims else 'lat'
lon_name = 'longitude' if 'longitude' in grid.dims else 'lon'

print(f"DEBUG: Grid dims before clipping: {grid.dims}")
print(f"DEBUG: Available lat range: {grid[lat_name].min().values} to {grid[lat_name].max().values}")
print(f"DEBUG: Available lon range: {grid[lon_name].min().values} to {grid[lon_name].max().values}")
print(f"DEBUG: Latitude coordinates: {grid[lat_name].values}")

# Get actual data bounds
data_lat_min = float(grid[lat_name].min().values)
data_lat_max = float(grid[lat_name].max().values)
data_lon_min = float(grid[lon_name].min().values)
data_lon_max = float(grid[lon_name].max().values)

# Kenya bounds
kenya_lat_min, kenya_lat_max = -5, 5
kenya_lon_min, kenya_lon_max = 33, 42

# Only clip if data actually extends beyond Kenya bounds
clip_lat_min = max(data_lat_min, kenya_lat_min)
clip_lat_max = min(data_lat_max, kenya_lat_max)
clip_lon_min = max(data_lon_min, kenya_lon_min)
clip_lon_max = min(data_lon_max, kenya_lon_max)

print(f"DEBUG: Clipping to lat:[{clip_lat_min}, {clip_lat_max}], lon:[{clip_lon_min}, {clip_lon_max}]")

# Use boolean indexing instead of slice to handle any coordinate order
if lat_name in grid.dims and lon_name in grid.dims:
    lat_mask = (grid[lat_name] >= clip_lat_min) & (grid[lat_name] <= clip_lat_max)
    lon_mask = (grid[lon_name] >= clip_lon_min) & (grid[lon_name] <= clip_lon_max)
    
    grid = grid.sel({lat_name: lat_mask, lon_name: lon_mask})
    
    print(f"DEBUG: Grid shape after clipping: {grid.shape}")
    print(f"DEBUG: Non-null values after clipping: {grid.count().values if isinstance(grid, xr.DataArray) else grid.notna().sum().sum()}")

# Check if there's any data left
if isinstance(grid, xr.DataArray):
    valid_count = grid.count().values
else:
    valid_count = grid.notna().sum().sum()

if valid_count == 0:
    print(f"ERROR: No valid data left after clipping")
    print(f"Grid content:\n{grid}")
    sys.exit(1)

# ------------------------------
# 7. Plot spatial map
# ------------------------------
plt.figure(figsize=(8,6))
ax = plt.axes(projection=ccrs.PlateCarree())

print(f"DEBUG: Grid type: {type(grid)}")
print(f"DEBUG: Grid dtype: {grid.dtype if hasattr(grid, 'dtype') else 'N/A'}")

try:
    if isinstance(grid, xr.DataArray):
        # Check if data is numeric
        if not pd.api.types.is_numeric_dtype(grid.dtype):
            print(f"ERROR: Grid data is not numeric. dtype: {grid.dtype}")
            sys.exit(1)
        mesh = grid.plot(ax=ax, cmap='coolwarm', transform=ccrs.PlateCarree(), add_colorbar=False)
    else:
        mesh = ax.pcolormesh(grid.columns, grid.index, grid.values, cmap='coolwarm', shading='auto')
except TypeError as e:
    print(f"ERROR: Cannot plot data. Details: {e}")
    print(f"Grid info: {grid}")
    sys.exit(1)

ax.coastlines()
ax.add_feature(cfeature.BORDERS, linestyle=':')
plt.colorbar(mesh, ax=ax, label=var)
plt.title(f"{var} Spatial Map {date_selected.date()} - Kenya")
plt.savefig(f"{var}_{date_selected.date()}_spatial_map.png", dpi=150)
plt.show()
print(f"Saved {var}_{date_selected.date()}_spatial_map.png")
