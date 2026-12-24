# M10 Temporal Metadata Review

## Calendar conventions

- Study period: 2015-2023.
- Original daily date labels preserved.
- IMD documented observation window ends at 08:30 IST (03:00 UTC).
- Exact IPED physical accumulation window remains unconfirmed pending review of source metadata.
- Different encoded reference epochs do not imply different calendar dates.

## References

- https://zenodo.org/records/15618220
- https://doi.org/10.1038/s41597-025-04474-2
- https://api.imd.gov.in/public/api_reference.html
- https://developers.google.com/earth-engine/datasets/catalog/IMD_RAINFALL

## Original source-file metadata

```json
[
  {
    "dataset": "IPED",
    "year": 2015,
    "file": "data\\raw\\iitd\\mean\\IPED_mean_2015.nc",
    "global_attributes": {
      "description": "Indian Precipitation Ensemble Dataset (IPED)",
      "principal investigator": "Dr. Manabendra Saharia (msaharia@iitd.ac.in)",
      "institution": "HydroSense Lab, IIT Delhi and Indian Meteorological Department",
      "contributors": "Anagha P, Manabendra Saharia, Sreejith O P",
      "website": "https://hydrosense.iitd.ac.in/",
      "dx": 0.1,
      "dy": 0.1
    },
    "time_attributes": {
      "units": "days since 1991-01-01",
      "calendar": "proleptic_gregorian"
    },
    "time_first": "8766",
    "time_last": "9130",
    "time_bounds_variable": null,
    "rainfall_attributes": {
      "spatial_ref": {
        "crs_wkt": "GEOGCS[\"WGS 84\",DATUM[\"WGS_1984\",SPHEROID[\"WGS 84\",6378137,298.257223563,AUTHORITY[\"EPSG\",\"7030\"]],AUTHORITY[\"EPSG\",\"6326\"]],PRIMEM[\"Greenwich\",0,AUTHORITY[\"EPSG\",\"8901\"]],UNIT[\"degree\",0.0174532925199433,AUTHORITY[\"EPSG\",\"9122\"]],AXIS[\"Latitude\",NORTH],AXIS[\"Longitude\",EAST],AUTHORITY[\"EPSG\",\"4326\"]]",
        "semi_major_axis": 6378137.0,
        "semi_minor_axis": 6356752.314245179,
        "inverse_flattening": 298.257223563,
        "reference_ellipsoid_name": "WGS 84",
        "longitude_of_prime_meridian": 0.0,
        "prime_meridian_name": "Greenwich",
        "geographic_crs_name": "WGS 84",
        "grid_mapping_name": "latitude_longitude",
        "spatial_ref": "GEOGCS[\"WGS 84\",DATUM[\"WGS_1984\",SPHEROID[\"WGS 84\",6378137,298.257223563,AUTHORITY[\"EPSG\",\"7030\"]],AUTHORITY[\"EPSG\",\"6326\"]],PRIMEM[\"Greenwich\",0,AUTHORITY[\"EPSG\",\"8901\"]],UNIT[\"degree\",0.0174532925199433,AUTHORITY[\"EPSG\",\"9122\"]],AXIS[\"Latitude\",NORTH],AXIS[\"Longitude\",EAST],AUTHORITY[\"EPSG\",\"4326\"]]",
        "GeoTransform": "68.14999999999985 0.09999999999999432 0.0 6.749999999999997 0.0 0.09999999999999964"
      },
      "pcp": {
        "_FillValue": "nan",
        "description": "precip",
        "units": "mm",
        "grid_mapping": "spatial_ref"
      }
    }
  },
  {
    "dataset": "IMD",
    "year": 2015,
    "file": "data\\raw\\imd\\RF25_ind2015_rfp25.nc",
    "global_attributes": {
      "history": "FERRET V6.82   20-Feb-26",
      "Conventions": "CF-1.0"
    },
    "time_attributes": {
      "units": "days since 1900-12-31 00:00:00",
      "axis": "T",
      "time_origin": "31-DEC-1900",
      "standard_name": "time"
    },
    "time_first": "41639.0",
    "time_last": "42003.0",
    "time_bounds_variable": null,
    "rainfall_attributes": {
      "RAINFALL": {
        "missing_value": "-999.0",
        "_FillValue": "-999.0",
        "long_name": "Rainfall",
        "units": "mm",
        "history": "From ind2015_rfp25.grd"
      }
    }
  },
  {
    "dataset": "IPED",
    "year": 2016,
    "file": "data\\raw\\iitd\\mean\\IPED_mean_2016.nc",
    "global_attributes": {
      "description": "Indian Precipitation Ensemble Dataset (IPED)",
      "principal investigator": "Dr. Manabendra Saharia (msaharia@iitd.ac.in)",
      "institution": "HydroSense Lab, IIT Delhi and Indian Meteorological Department",
      "contributors": "Anagha P, Manabendra Saharia, Sreejith O P",
      "website": "https://hydrosense.iitd.ac.in/",
      "dx": 0.1,
      "dy": 0.1
    },
    "time_attributes": {
      "units": "days since 1991-01-01",
      "calendar": "proleptic_gregorian"
    },
    "time_first": "9131",
    "time_last": "9496",
    "time_bounds_variable": null,
    "rainfall_attributes": {
      "spatial_ref": {
        "crs_wkt": "GEOGCS[\"WGS 84\",DATUM[\"WGS_1984\",SPHEROID[\"WGS 84\",6378137,298.257223563,AUTHORITY[\"EPSG\",\"7030\"]],AUTHORITY[\"EPSG\",\"6326\"]],PRIMEM[\"Greenwich\",0,AUTHORITY[\"EPSG\",\"8901\"]],UNIT[\"degree\",0.0174532925199433,AUTHORITY[\"EPSG\",\"9122\"]],AXIS[\"Latitude\",NORTH],AXIS[\"Longitude\",EAST],AUTHORITY[\"EPSG\",\"4326\"]]",
        "semi_major_axis": 6378137.0,
        "semi_minor_axis": 6356752.314245179,
        "inverse_flattening": 298.257223563,
        "reference_ellipsoid_name": "WGS 84",
        "longitude_of_prime_meridian": 0.0,
        "prime_meridian_name": "Greenwich",
        "geographic_crs_name": "WGS 84",
        "grid_mapping_name": "latitude_longitude",
        "spatial_ref": "GEOGCS[\"WGS 84\",DATUM[\"WGS_1984\",SPHEROID[\"WGS 84\",6378137,298.257223563,AUTHORITY[\"EPSG\",\"7030\"]],AUTHORITY[\"EPSG\",\"6326\"]],PRIMEM[\"Greenwich\",0,AUTHORITY[\"EPSG\",\"8901\"]],UNIT[\"degree\",0.0174532925199433,AUTHORITY[\"EPSG\",\"9122\"]],AXIS[\"Latitude\",NORTH],AXIS[\"Longitude\",EAST],AUTHORITY[\"EPSG\",\"4326\"]]",
        "GeoTransform": "68.14999999999985 0.09999999999999432 0.0 6.749999999999997 0.0 0.09999999999999964"
      },
      "pcp": {
        "_FillValue": "nan",
        "description": "precip",
        "units": "mm",
        "grid_mapping": "spatial_ref"
      }
    }
  },
  {
    "dataset": "IMD",
    "year": 2016,
    "file": "data\\raw\\imd\\RF25_ind2016_rfp25.nc",
    "global_attributes": {
      "history": "FERRET V6.82   20-Feb-26",
      "Conventions": "CF-1.0"
    },
    "time_attributes": {
      "units": "days since 1900-12-31 00:00:00",
      "axis": "T",
      "time_origin": "31-DEC-1900",
      "standard_name": "time"
    },
    "time_first": "42004.0",
    "time_last": "42369.0",
    "time_bounds_variable": null,
    "rainfall_attributes": {
      "RAINFALL": {
        "missing_value": "-999.0",
        "_FillValue": "-999.0",
        "long_name": "Rainfall",
        "units": "mm",
        "history": "From ind2016_rfp25.grd"
      }
    }
  },
  {
    "dataset": "IPED",
    "year": 2017,
    "file": "data\\raw\\iitd\\mean\\IPED_mean_2017.nc",
    "global_attributes": {
      "description": "Indian Precipitation Ensemble Dataset (IPED)",
      "principal investigator": "Dr. Manabendra Saharia (msaharia@iitd.ac.in)",
      "institution": "HydroSense Lab, IIT Delhi and Indian Meteorological Department",
      "contributors": "Anagha P, Manabendra Saharia, Sreejith O P",
      "website": "https://hydrosense.iitd.ac.in/",
      "dx": 0.1,
      "dy": 0.1
    },
    "time_attributes": {
      "units": "days since 1991-01-01",
      "calendar": "proleptic_gregorian"
    },
    "time_first": "9497",
    "time_last": "9861",
    "time_bounds_variable": null,
    "rainfall_attributes": {
      "spatial_ref": {
        "crs_wkt": "GEOGCS[\"WGS 84\",DATUM[\"WGS_1984\",SPHEROID[\"WGS 84\",6378137,298.257223563,AUTHORITY[\"EPSG\",\"7030\"]],AUTHORITY[\"EPSG\",\"6326\"]],PRIMEM[\"Greenwich\",0,AUTHORITY[\"EPSG\",\"8901\"]],UNIT[\"degree\",0.0174532925199433,AUTHORITY[\"EPSG\",\"9122\"]],AXIS[\"Latitude\",NORTH],AXIS[\"Longitude\",EAST],AUTHORITY[\"EPSG\",\"4326\"]]",
        "semi_major_axis": 6378137.0,
        "semi_minor_axis": 6356752.314245179,
        "inverse_flattening": 298.257223563,
        "reference_ellipsoid_name": "WGS 84",
        "longitude_of_prime_meridian": 0.0,
        "prime_meridian_name": "Greenwich",
        "geographic_crs_name": "WGS 84",
        "grid_mapping_name": "latitude_longitude",
        "spatial_ref": "GEOGCS[\"WGS 84\",DATUM[\"WGS_1984\",SPHEROID[\"WGS 84\",6378137,298.257223563,AUTHORITY[\"EPSG\",\"7030\"]],AUTHORITY[\"EPSG\",\"6326\"]],PRIMEM[\"Greenwich\",0,AUTHORITY[\"EPSG\",\"8901\"]],UNIT[\"degree\",0.0174532925199433,AUTHORITY[\"EPSG\",\"9122\"]],AXIS[\"Latitude\",NORTH],AXIS[\"Longitude\",EAST],AUTHORITY[\"EPSG\",\"4326\"]]",
        "GeoTransform": "68.14999999999985 0.09999999999999432 0.0 6.749999999999997 0.0 0.09999999999999964"
      },
      "pcp": {
        "_FillValue": "nan",
        "description": "precip",
        "units": "mm",
        "grid_mapping": "spatial_ref"
      }
    }
  },
  {
    "dataset": "IMD",
    "year": 2017,
    "file": "data\\raw\\imd\\RF25_ind2017_rfp25.nc",
    "global_attributes": {
      "history": "FERRET V6.82   20-Feb-26",
      "Conventions": "CF-1.0"
    },
    "time_attributes": {
      "units": "days since 1900-12-31 00:00:00",
      "axis": "T",
      "time_origin": "31-DEC-1900",
      "standard_name": "time"
    },
    "time_first": "42370.0",
    "time_last": "42734.0",
    "time_bounds_variable": null,
    "rainfall_attributes": {
      "RAINFALL": {
        "missing_value": "-999.0",
        "_FillValue": "-999.0",
        "long_name": "Rainfall",
        "units": "mm",
        "history": "From ind2017_rfp25.grd"
      }
    }
  },
  {
    "dataset": "IPED",
    "year": 2018,
    "file": "data\\raw\\iitd\\mean\\IPED_mean_2018.nc",
    "global_attributes": {
      "description": "Indian Precipitation Ensemble Dataset (IPED)",
      "principal investigator": "Dr. Manabendra Saharia (msaharia@iitd.ac.in)",
      "institution": "HydroSense Lab, IIT Delhi and Indian Meteorological Department",
      "contributors": "Anagha P, Manabendra Saharia, Sreejith O P",
      "website": "https://hydrosense.iitd.ac.in/",
      "dx": 0.1,
      "dy": 0.1
    },
    "time_attributes": {
      "units": "days since 1991-01-01",
      "calendar": "proleptic_gregorian"
    },
    "time_first": "9862",
    "time_last": "10226",
    "time_bounds_variable": null,
    "rainfall_attributes": {
      "spatial_ref": {
        "crs_wkt": "GEOGCS[\"WGS 84\",DATUM[\"WGS_1984\",SPHEROID[\"WGS 84\",6378137,298.257223563,AUTHORITY[\"EPSG\",\"7030\"]],AUTHORITY[\"EPSG\",\"6326\"]],PRIMEM[\"Greenwich\",0,AUTHORITY[\"EPSG\",\"8901\"]],UNIT[\"degree\",0.0174532925199433,AUTHORITY[\"EPSG\",\"9122\"]],AXIS[\"Latitude\",NORTH],AXIS[\"Longitude\",EAST],AUTHORITY[\"EPSG\",\"4326\"]]",
        "semi_major_axis": 6378137.0,
        "semi_minor_axis": 6356752.314245179,
        "inverse_flattening": 298.257223563,
        "reference_ellipsoid_name": "WGS 84",
        "longitude_of_prime_meridian": 0.0,
        "prime_meridian_name": "Greenwich",
        "geographic_crs_name": "WGS 84",
        "grid_mapping_name": "latitude_longitude",
        "spatial_ref": "GEOGCS[\"WGS 84\",DATUM[\"WGS_1984\",SPHEROID[\"WGS 84\",6378137,298.257223563,AUTHORITY[\"EPSG\",\"7030\"]],AUTHORITY[\"EPSG\",\"6326\"]],PRIMEM[\"Greenwich\",0,AUTHORITY[\"EPSG\",\"8901\"]],UNIT[\"degree\",0.0174532925199433,AUTHORITY[\"EPSG\",\"9122\"]],AXIS[\"Latitude\",NORTH],AXIS[\"Longitude\",EAST],AUTHORITY[\"EPSG\",\"4326\"]]",
        "GeoTransform": "68.14999999999985 0.09999999999999432 0.0 6.749999999999997 0.0 0.09999999999999964"
      },
      "pcp": {
        "_FillValue": "nan",
        "description": "precip",
        "units": "mm",
        "grid_mapping": "spatial_ref"
      }
    }
  },
  {
    "dataset": "IMD",
    "year": 2018,
    "file": "data\\raw\\imd\\RF25_ind2018_rfp25.nc",
    "global_attributes": {
      "history": "FERRET V6.82   20-Feb-26",
      "Conventions": "CF-1.0"
    },
    "time_attributes": {
      "units": "days since 1900-12-31 00:00:00",
      "axis": "T",
      "time_origin": "31-DEC-1900",
      "standard_name": "time"
    },
    "time_first": "42735.0",
    "time_last": "43099.0",
    "time_bounds_variable": null,
    "rainfall_attributes": {
      "RAINFALL": {
        "missing_value": "-999.0",
        "_FillValue": "-999.0",
        "long_name": "Rainfall",
        "units": "mm",
        "history": "From ind2018_rfp25.grd"
      }
    }
  },
  {
    "dataset": "IPED",
    "year": 2019,
    "file": "data\\raw\\iitd\\mean\\IPED_mean_2019.nc",
    "global_attributes": {
      "description": "Indian Precipitation Ensemble Dataset (IPED)",
      "principal investigator": "Dr. Manabendra Saharia (msaharia@iitd.ac.in)",
      "institution": "HydroSense Lab, IIT Delhi and Indian Meteorological Department",
      "contributors": "Anagha P, Manabendra Saharia, Sreejith O P",
      "website": "https://hydrosense.iitd.ac.in/",
      "dx": 0.1,
      "dy": 0.1
    },
    "time_attributes": {
      "units": "days since 1991-01-01",
      "calendar": "proleptic_gregorian"
    },
    "time_first": "10227",
    "time_last": "10591",
    "time_bounds_variable": null,
    "rainfall_attributes": {
      "spatial_ref": {
        "crs_wkt": "GEOGCS[\"WGS 84\",DATUM[\"WGS_1984\",SPHEROID[\"WGS 84\",6378137,298.257223563,AUTHORITY[\"EPSG\",\"7030\"]],AUTHORITY[\"EPSG\",\"6326\"]],PRIMEM[\"Greenwich\",0,AUTHORITY[\"EPSG\",\"8901\"]],UNIT[\"degree\",0.0174532925199433,AUTHORITY[\"EPSG\",\"9122\"]],AXIS[\"Latitude\",NORTH],AXIS[\"Longitude\",EAST],AUTHORITY[\"EPSG\",\"4326\"]]",
        "semi_major_axis": 6378137.0,
        "semi_minor_axis": 6356752.314245179,
        "inverse_flattening": 298.257223563,
        "reference_ellipsoid_name": "WGS 84",
        "longitude_of_prime_meridian": 0.0,
        "prime_meridian_name": "Greenwich",
        "geographic_crs_name": "WGS 84",
        "grid_mapping_name": "latitude_longitude",
        "spatial_ref": "GEOGCS[\"WGS 84\",DATUM[\"WGS_1984\",SPHEROID[\"WGS 84\",6378137,298.257223563,AUTHORITY[\"EPSG\",\"7030\"]],AUTHORITY[\"EPSG\",\"6326\"]],PRIMEM[\"Greenwich\",0,AUTHORITY[\"EPSG\",\"8901\"]],UNIT[\"degree\",0.0174532925199433,AUTHORITY[\"EPSG\",\"9122\"]],AXIS[\"Latitude\",NORTH],AXIS[\"Longitude\",EAST],AUTHORITY[\"EPSG\",\"4326\"]]",
        "GeoTransform": "68.14999999999985 0.09999999999999432 0.0 6.749999999999997 0.0 0.09999999999999964"
      },
      "pcp": {
        "_FillValue": "nan",
        "description": "precip",
        "units": "mm",
        "grid_mapping": "spatial_ref"
      }
    }
  },
  {
    "dataset": "IMD",
    "year": 2019,
    "file": "data\\raw\\imd\\RF25_ind2019_rfp25.nc",
    "global_attributes": {
      "history": "FERRET V6.82   20-Feb-26",
      "Conventions": "CF-1.0"
    },
    "time_attributes": {
      "units": "days since 1900-12-31 00:00:00",
      "axis": "T",
      "time_origin": "31-DEC-1900",
      "standard_name": "time"
    },
    "time_first": "43100.0",
    "time_last": "43464.0",
    "time_bounds_variable": null,
    "rainfall_attributes": {
      "RAINFALL": {
        "missing_value": "-999.0",
        "_FillValue": "-999.0",
        "long_name": "Rainfall",
        "units": "mm",
        "history": "From ind2019_rfp25.grd"
      }
    }
  },
  {
    "dataset": "IPED",
    "year": 2020,
    "file": "data\\raw\\iitd\\mean\\IPED_mean_2020.nc",
    "global_attributes": {
      "description": "Indian Precipitation Ensemble Dataset (IPED)",
      "principal investigator": "Dr. Manabendra Saharia (msaharia@iitd.ac.in)",
      "institution": "HydroSense Lab, IIT Delhi and Indian Meteorological Department",
      "contributors": "Anagha P, Manabendra Saharia, Sreejith O P",
      "website": "https://hydrosense.iitd.ac.in/",
      "dx": 0.1,
      "dy": 0.1
    },
    "time_attributes": {
      "units": "days since 1991-01-01",
      "calendar": "proleptic_gregorian"
    },
    "time_first": "10592",
    "time_last": "10957",
    "time_bounds_variable": null,
    "rainfall_attributes": {
      "spatial_ref": {
        "crs_wkt": "GEOGCS[\"WGS 84\",DATUM[\"WGS_1984\",SPHEROID[\"WGS 84\",6378137,298.257223563,AUTHORITY[\"EPSG\",\"7030\"]],AUTHORITY[\"EPSG\",\"6326\"]],PRIMEM[\"Greenwich\",0,AUTHORITY[\"EPSG\",\"8901\"]],UNIT[\"degree\",0.0174532925199433,AUTHORITY[\"EPSG\",\"9122\"]],AXIS[\"Latitude\",NORTH],AXIS[\"Longitude\",EAST],AUTHORITY[\"EPSG\",\"4326\"]]",
        "semi_major_axis": 6378137.0,
        "semi_minor_axis": 6356752.314245179,
        "inverse_flattening": 298.257223563,
        "reference_ellipsoid_name": "WGS 84",
        "longitude_of_prime_meridian": 0.0,
        "prime_meridian_name": "Greenwich",
        "geographic_crs_name": "WGS 84",
        "grid_mapping_name": "latitude_longitude",
        "spatial_ref": "GEOGCS[\"WGS 84\",DATUM[\"WGS_1984\",SPHEROID[\"WGS 84\",6378137,298.257223563,AUTHORITY[\"EPSG\",\"7030\"]],AUTHORITY[\"EPSG\",\"6326\"]],PRIMEM[\"Greenwich\",0,AUTHORITY[\"EPSG\",\"8901\"]],UNIT[\"degree\",0.0174532925199433,AUTHORITY[\"EPSG\",\"9122\"]],AXIS[\"Latitude\",NORTH],AXIS[\"Longitude\",EAST],AUTHORITY[\"EPSG\",\"4326\"]]",
        "GeoTransform": "68.14999999999985 0.09999999999999432 0.0 6.749999999999997 0.0 0.09999999999999964"
      },
      "pcp": {
        "_FillValue": "nan",
        "description": "precip",
        "units": "mm",
        "grid_mapping": "spatial_ref"
      }
    }
  },
  {
    "dataset": "IMD",
    "year": 2020,
    "file": "data\\raw\\imd\\RF25_ind2020_rfp25.nc",
    "global_attributes": {
      "history": "FERRET V6.82   20-Feb-26",
      "Conventions": "CF-1.0"
    },
    "time_attributes": {
      "units": "days since 1900-12-31 00:00:00",
      "axis": "T",
      "time_origin": "31-DEC-1900",
      "standard_name": "time"
    },
    "time_first": "43465.0",
    "time_last": "43830.0",
    "time_bounds_variable": null,
    "rainfall_attributes": {
      "RAINFALL": {
        "missing_value": "-999.0",
        "_FillValue": "-999.0",
        "long_name": "Rainfall",
        "units": "mm",
        "history": "From ind2020_rfp25.grd"
      }
    }
  },
  {
    "dataset": "IPED",
    "year": 2021,
    "file": "data\\raw\\iitd\\mean\\IPED_mean_2021.nc",
    "global_attributes": {
      "description": "Indian Precipitation Ensemble Dataset (IPED)",
      "principal investigator": "Dr. Manabendra Saharia (msaharia@iitd.ac.in)",
      "institution": "HydroSense Lab, IIT Delhi and Indian Meteorological Department",
      "contributors": "Anagha P, Manabendra Saharia, Sreejith O P",
      "website": "https://hydrosense.iitd.ac.in/",
      "dx": 0.1,
      "dy": 0.1
    },
    "time_attributes": {
      "units": "days since 1991-01-01",
      "calendar": "proleptic_gregorian"
    },
    "time_first": "10958",
    "time_last": "11322",
    "time_bounds_variable": null,
    "rainfall_attributes": {
      "spatial_ref": {
        "crs_wkt": "GEOGCS[\"WGS 84\",DATUM[\"WGS_1984\",SPHEROID[\"WGS 84\",6378137,298.257223563,AUTHORITY[\"EPSG\",\"7030\"]],AUTHORITY[\"EPSG\",\"6326\"]],PRIMEM[\"Greenwich\",0,AUTHORITY[\"EPSG\",\"8901\"]],UNIT[\"degree\",0.0174532925199433,AUTHORITY[\"EPSG\",\"9122\"]],AXIS[\"Latitude\",NORTH],AXIS[\"Longitude\",EAST],AUTHORITY[\"EPSG\",\"4326\"]]",
        "semi_major_axis": 6378137.0,
        "semi_minor_axis": 6356752.314245179,
        "inverse_flattening": 298.257223563,
        "reference_ellipsoid_name": "WGS 84",
        "longitude_of_prime_meridian": 0.0,
        "prime_meridian_name": "Greenwich",
        "geographic_crs_name": "WGS 84",
        "grid_mapping_name": "latitude_longitude",
        "spatial_ref": "GEOGCS[\"WGS 84\",DATUM[\"WGS_1984\",SPHEROID[\"WGS 84\",6378137,298.257223563,AUTHORITY[\"EPSG\",\"7030\"]],AUTHORITY[\"EPSG\",\"6326\"]],PRIMEM[\"Greenwich\",0,AUTHORITY[\"EPSG\",\"8901\"]],UNIT[\"degree\",0.0174532925199433,AUTHORITY[\"EPSG\",\"9122\"]],AXIS[\"Latitude\",NORTH],AXIS[\"Longitude\",EAST],AUTHORITY[\"EPSG\",\"4326\"]]",
        "GeoTransform": "68.04999999999986 0.09999999999999432 0.0 6.749999999999997 0.0 0.09999999999999964"
      },
      "pcp": {
        "_FillValue": "nan",
        "description": "precip",
        "units": "mm",
        "grid_mapping": "spatial_ref"
      }
    }
  },
  {
    "dataset": "IMD",
    "year": 2021,
    "file": "data\\raw\\imd\\RF25_ind2021_rfp25.nc",
    "global_attributes": {
      "history": "FERRET V6.82   20-Feb-26",
      "Conventions": "CF-1.0"
    },
    "time_attributes": {
      "units": "days since 1900-12-31 00:00:00",
      "axis": "T",
      "time_origin": "31-DEC-1900",
      "standard_name": "time"
    },
    "time_first": "43831.0",
    "time_last": "44195.0",
    "time_bounds_variable": null,
    "rainfall_attributes": {
      "RAINFALL": {
        "missing_value": "-999.0",
        "_FillValue": "-999.0",
        "long_name": "Rainfall",
        "units": "mm",
        "history": "From ind2021_rfp25.grd"
      }
    }
  },
  {
    "dataset": "IPED",
    "year": 2022,
    "file": "data\\raw\\iitd\\mean\\IPED_mean_2022.nc",
    "global_attributes": {
      "description": "Indian Precipitation Ensemble Dataset (IPED)",
      "principal investigator": "Dr. Manabendra Saharia (msaharia@iitd.ac.in)",
      "institution": "HydroSense Lab, IIT Delhi and Indian Meteorological Department",
      "contributors": "Anagha P, Manabendra Saharia, Sreejith O P",
      "website": "https://hydrosense.iitd.ac.in/",
      "dx": 0.1,
      "dy": 0.1
    },
    "time_attributes": {
      "units": "days since 1991-01-01",
      "calendar": "proleptic_gregorian"
    },
    "time_first": "11323",
    "time_last": "11687",
    "time_bounds_variable": null,
    "rainfall_attributes": {
      "spatial_ref": {
        "crs_wkt": "GEOGCS[\"WGS 84\",DATUM[\"WGS_1984\",SPHEROID[\"WGS 84\",6378137,298.257223563,AUTHORITY[\"EPSG\",\"7030\"]],AUTHORITY[\"EPSG\",\"6326\"]],PRIMEM[\"Greenwich\",0,AUTHORITY[\"EPSG\",\"8901\"]],UNIT[\"degree\",0.0174532925199433,AUTHORITY[\"EPSG\",\"9122\"]],AXIS[\"Latitude\",NORTH],AXIS[\"Longitude\",EAST],AUTHORITY[\"EPSG\",\"4326\"]]",
        "semi_major_axis": 6378137.0,
        "semi_minor_axis": 6356752.314245179,
        "inverse_flattening": 298.257223563,
        "reference_ellipsoid_name": "WGS 84",
        "longitude_of_prime_meridian": 0.0,
        "prime_meridian_name": "Greenwich",
        "geographic_crs_name": "WGS 84",
        "grid_mapping_name": "latitude_longitude",
        "spatial_ref": "GEOGCS[\"WGS 84\",DATUM[\"WGS_1984\",SPHEROID[\"WGS 84\",6378137,298.257223563,AUTHORITY[\"EPSG\",\"7030\"]],AUTHORITY[\"EPSG\",\"6326\"]],PRIMEM[\"Greenwich\",0,AUTHORITY[\"EPSG\",\"8901\"]],UNIT[\"degree\",0.0174532925199433,AUTHORITY[\"EPSG\",\"9122\"]],AXIS[\"Latitude\",NORTH],AXIS[\"Longitude\",EAST],AUTHORITY[\"EPSG\",\"4326\"]]",
        "GeoTransform": "68.04999999999986 0.09999999999999432 0.0 6.749999999999997 0.0 0.09999999999999964"
      },
      "pcp": {
        "_FillValue": "nan",
        "description": "precip",
        "units": "mm",
        "grid_mapping": "spatial_ref"
      }
    }
  },
  {
    "dataset": "IMD",
    "year": 2022,
    "file": "data\\raw\\imd\\RF25_ind2022_rfp25.nc",
    "global_attributes": {
      "history": "FERRET V6.82   20-Feb-26",
      "Conventions": "CF-1.0"
    },
    "time_attributes": {
      "units": "days since 1900-12-31 00:00:00",
      "axis": "T",
      "time_origin": "31-DEC-1900",
      "standard_name": "time"
    },
    "time_first": "44196.0",
    "time_last": "44560.0",
    "time_bounds_variable": null,
    "rainfall_attributes": {
      "RAINFALL": {
        "missing_value": "-999.0",
        "_FillValue": "-999.0",
        "long_name": "Rainfall",
        "units": "mm",
        "history": "From ind2022_rfp25.grd"
      }
    }
  },
  {
    "dataset": "IPED",
    "year": 2023,
    "file": "data\\raw\\iitd\\mean\\IPED_mean_2023.nc",
    "global_attributes": {
      "description": "Indian Precipitation Ensemble Dataset (IPED)",
      "principal investigator": "Dr. Manabendra Saharia (msaharia@iitd.ac.in)",
      "institution": "HydroSense Lab, IIT Delhi and Indian Meteorological Department",
      "contributors": "Anagha P, Manabendra Saharia, Sreejith O P",
      "website": "https://hydrosense.iitd.ac.in/",
      "dx": 0.1,
      "dy": 0.1
    },
    "time_attributes": {
      "units": "days since 1991-01-01",
      "calendar": "proleptic_gregorian"
    },
    "time_first": "11688",
    "time_last": "12052",
    "time_bounds_variable": null,
    "rainfall_attributes": {
      "spatial_ref": {
        "crs_wkt": "GEOGCS[\"WGS 84\",DATUM[\"WGS_1984\",SPHEROID[\"WGS 84\",6378137,298.257223563,AUTHORITY[\"EPSG\",\"7030\"]],AUTHORITY[\"EPSG\",\"6326\"]],PRIMEM[\"Greenwich\",0,AUTHORITY[\"EPSG\",\"8901\"]],UNIT[\"degree\",0.0174532925199433,AUTHORITY[\"EPSG\",\"9122\"]],AXIS[\"Latitude\",NORTH],AXIS[\"Longitude\",EAST],AUTHORITY[\"EPSG\",\"4326\"]]",
        "semi_major_axis": 6378137.0,
        "semi_minor_axis": 6356752.314245179,
        "inverse_flattening": 298.257223563,
        "reference_ellipsoid_name": "WGS 84",
        "longitude_of_prime_meridian": 0.0,
        "prime_meridian_name": "Greenwich",
        "geographic_crs_name": "WGS 84",
        "grid_mapping_name": "latitude_longitude",
        "spatial_ref": "GEOGCS[\"WGS 84\",DATUM[\"WGS_1984\",SPHEROID[\"WGS 84\",6378137,298.257223563,AUTHORITY[\"EPSG\",\"7030\"]],AUTHORITY[\"EPSG\",\"6326\"]],PRIMEM[\"Greenwich\",0,AUTHORITY[\"EPSG\",\"8901\"]],UNIT[\"degree\",0.0174532925199433,AUTHORITY[\"EPSG\",\"9122\"]],AXIS[\"Latitude\",NORTH],AXIS[\"Longitude\",EAST],AUTHORITY[\"EPSG\",\"4326\"]]",
        "GeoTransform": "68.04999999999986 0.09999999999999432 0.0 6.749999999999997 0.0 0.09999999999999964"
      },
      "pcp": {
        "_FillValue": "nan",
        "description": "precip",
        "units": "mm",
        "grid_mapping": "spatial_ref"
      }
    }
  },
  {
    "dataset": "IMD",
    "year": 2023,
    "file": "data\\raw\\imd\\RF25_ind2023_rfp25.nc",
    "global_attributes": {
      "history": "FERRET V6.82   20-Feb-26",
      "Conventions": "CF-1.0"
    },
    "time_attributes": {
      "units": "days since 1900-12-31 00:00:00",
      "axis": "T",
      "time_origin": "31-DEC-1900",
      "standard_name": "time"
    },
    "time_first": "44561.0",
    "time_last": "44925.0",
    "time_bounds_variable": null,
    "rainfall_attributes": {
      "RAINFALL": {
        "missing_value": "-999.0",
        "_FillValue": "-999.0",
        "long_name": "Rainfall",
        "units": "mm",
        "history": "From ind2023_rfp25.grd"
      }
    }
  }
]
```
