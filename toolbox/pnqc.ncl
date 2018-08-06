;*******************************************
; valid_range_simu.ncl
;
; Pierre Nabat - 06/2018
; Adapted by S.Senesi (system interface, parallel run)
;*******************************************

; works on beaufix with NCARG_ROOT=$NCL_DIR
load "$NCARG_ROOT/lib/ncarg/nclscripts/csm/gsn_code.ncl"  
load "$NCARG_ROOT/lib/ncarg/nclscripts/csm/gsn_csm.ncl"
load "$NCARG_ROOT/lib/ncarg/nclscripts/csm/contributed.ncl"


undef("area_global_rectilinear_grid")
function area_global_rectilinear_grid (lat[*]:numeric, lon[*], opt[1]:logical)
;
; Area (approximate) of a global rectilinear grid cells.
; This could be modified for non-global grids by adding
;     the left and right and left dx.
local rearth, nlat, mlon, pi, rad, rr, dlon, dx, dy
    , area_lat, area_grid, area_total, area_sphere  
begin
  rearth = 6371.220d0            ; default; meters
  if (opt .and. isatt(opt, "rearth")) then
      rearth = opt@rearth 
  end if

  nlat   = dimsizes(lat)
  mlon   = dimsizes(lon)

  pi     = 4d0*atan(1.0d0)
  rad    = pi/180d0
  rr     = rearth*rad
  dlon   = rr*(lon(2)-lon(1))

  dx     = dlon*cos(lat*rad)   ; lon spacing at each latitude

  if (lat(0).lt.-89.9999d0) then ; force exact 0.0, rounding issue
      dx(0)  = 0.0d0
  end if
  if (lat(nlat-1).gt.89.9999d0) then
      dx(nlat-1)  = 0.0d0
  end if
                               ; lat can have variable spacing
  dy           = new (nlat, "double", "No_FillValue")
  dy(0)        = (lat(1)-lat(0))*rr
  dy(1:nlat-2) = (lat(2:)-lat(1:nlat-2))*rr
  dy(nlat-1)   = (lat(nlat-1)-lat(nlat-2))*rr

  area_lat      = dx*dy        ; [*]
  area_grid     = conform_dims( (/nlat,mlon/), area_lat, 0)
  area_total    = sum( area_grid )

  area_sphere   = 4d0*pi*rearth^2

  area_grid@long_name  = "area of each grid cell"
  area_grid@units      = "km^2"
  area_grid@area_total = area_total      ; scalar
  area_grid@area_lat   = area_lat        ; [*]
  area_grid@rearth     = rearth          ; scalar
  area_grid@area_sphere= area_sphere     ; scalar
  area_grid@area_ratio = area_total/area_sphere    ; scalar

  area_grid!0   = "lat"
  area_grid!1   = "lon"
  area_grid&lat =  lat
  area_grid&lon =  lon

  return(area_grid)
end



begin
  nlat=128
  nlon=256
  latr = latGau(nlat, "lat", "latitude", "degrees_north")
  lonr = lonGlobeF(nlon, "lon", "longitude", "degrees_east")
  area1 = area_global_rectilinear_grid (latr, lonr, False) 

; (if ESM with DR maison 
;  in liste_vars_NAMESIMU.txt replace 
;       the second od550dust by od550dust_bin1
;       the third od550dust by od550dust_bin2
;       the second od550ss by od550ss_bin1
;       the third od550ss by od550ss_bin2       )

; ************* SIMULATION, its DIR, and possibly its files ****************
  ; must receive a directory name 
  dir_simu=getenv("pnqc_dir")+"/"
  ; can receive a list of filenames (otherwise process whole dir)
  files=getenv("pnqc_files")

; ************ INPUT FILES ********
  if (ismissing(files) .or. (str_strip(files) .eq. "")) then 
    files_in=systemfunc("cd "+dir_simu+" ; ls *nc")
  else
    ;printVarSummary(files)
    space     = " "
    tab       = str_get_tab()
    delimiter = space + tab
    files_in=str_split(files,delimiter)
    ; We want to generate an output filename which is unique in the context
    ; where this script is launched in parallel on various file sets
    ; We use some parts of the first filename : fields 1, 2, 7 of e.g.
    ; abs550aer_AERmon_CNRM-CM6-1_amip_r98i1p1f2_gr_197901-197902.nc
    fields=str_split(files_in(0),"_")
    if (dimsizes(fields) .gt. 6 ) then
      outfn="pnqcout_"+fields(0)+"_"+fields(1)+"_"+fields(5)+"_"+fields(6)+".txt"
    else
      if (dimsizes(fields) .gt. 5 ) then
        outfn="pnqcout_"+fields(0)+"_"+fields(1)+"_"+fields(5)+".txt"
      else
        print("!!! pnqc : Issue finding filename segments in"+files_in(0))
        exit
      end if
    end if
  end if
    
  nvar=dimsizes(files_in)
  
  do k=0,nvar(0)-1
    ;print("processing "+files_in(k))
    f = addfile(dir_simu+files_in(k),"r")
    var_in=systemfunc("echo "+files_in(k)+" | sed -e 's/_.*$//'")
    tmp = f->$var_in$
    maxval = max(tmp)
    minval = min(tmp)
    ndim=dimsizes(tmp)
    ndimdim=dimsizes(ndim)
    if (ndimdim.ge.2) then
      if (ndim(ndimdim-1).eq.nlon .and. ndim(ndimdim-2).eq.nlat) then
        avgval = avg(wgt_areaave2(tmp,area1,0))
      else
        avgval = avg(tmp)
      end if
    else
      avgval = avg(tmp)
    end if
    units = tmp@units
    ;print(tostring(nmiss)+" % missing values in "+tostring(files_in(k,0)))
    if (.not.(ismissing(avgval))) then
      if (avgval.gt.maxval .or. avgval.lt.minval) then
        write_table(fileout,"a",[/"Attention !"/],"%s")
      end if
    end if

    if ismissing(files) then 
      print_table([/avgval,minval,maxval,units,files_in(k)/],"avg : %10.4g   min : %10.4g   max : %10.4g %10s | %s")
    else
      write_table(outfn,"a",[/avgval,minval,maxval,units,files_in(k)/],"avg : %10.4g   min : %10.4g   max : %10.4g %10s | %s")
    end if
    delete(tmp)
    delete(minval)
    delete(maxval)
    delete(avgval)
    delete(ndim)
  end do
  
end


