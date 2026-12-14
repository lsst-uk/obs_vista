"""Metadata translator for VISTA VIRCAM headers."""

__all__ = ("VircamTranslator", )

from astro_metadata_translator import cache_translation, FitsTranslator
from astro_metadata_translator.translators.helpers import tracking_from_degree_headers
import astropy.units as u
from astropy.time import Time
from astropy.coordinates import Angle, AltAz, EarthLocation
from astropy.io import fits

# VISTA's position, used if a header lacks ESO TEL GEOLAT/GEOLON/GEOELEV.
# Values from the VISTA headers.
VISTA_LATITUDE = -24.6157  # deg
VISTA_LONGITUDE = -70.3976  # deg, east positive
VISTA_ELEVATION = 2530.0  # m


class VircamTranslator(FitsTranslator):
    """Metadata translator for VISTA VIRCAM FITS headers.

    It translates the CASU-processed multi-extension files, in which each
    detector's header is merged with the primary header. The translator lives
    in obs_vista rather than astro_metadata_translator, and is imported by
    ``_instrument.py`` and ``rawFormatter.py`` so that it is registered.

    On the sky, in the default instrument rotator position, +Y is north and
    +X is west
    (https://www.eso.org/sci/facilities/paranal/instruments/vircam/inst.html).
    """

    name = "VIRCAM"
    """Name of this translation class."""

    supported_instrument = "VIRCAM"
    """Supports the VIRCAM instrument."""

    _const_map = {
        "boresight_rotation_coord": "sky",
        "detector_group": None,
        "science_program": None,
        "pressure": 985. * u.hPa,
        "relative_humidity": None,
    }
    """Properties that cannot be read from the headers."""

    _trivial_map = {
        "detector_num": "ESO DET CHIP NO",
        "detector_serial": "ESO DET CHIP NO",
        "exposure_time": ("EXPTIME", dict(unit=u.s)),
        "dark_time": ("EXPTIME", dict(unit=u.s)),
        "object": "ORIGIN",
        "telescope": ("TELESCOP", dict(default="VISTA")),
        "instrument": ("INSTRUME", dict(default="VIRCAM")),
    }
    """Properties taken directly from a header keyword."""

    @classmethod
    def can_translate(cls, header, filename=None):
        """Whether this translator understands the header: INSTRUME = VIRCAM.

        Parameters
        ----------
        header : `dict`-like
            Header to convert to standardized form.
        filename : `str`, optional
            Name of file being translated.

        Returns
        -------
        can : `bool`
            `True` if the header is recognized by this class. `False`
            otherwise.
        """
        # Only check INSTRUME if it is really there, because of the
        # defaulting behaviour of the base class.
        if "INSTRUME" in header:
            return super().can_translate(header, filename=filename)
        return False

    @cache_translation
    def to_datetime_begin(self):
        # Docstring will be inherited. Property defined in properties.py
        self._used_these_cards("DATE-OBS")
        return Time(self._header["DATE-OBS"], format="isot", scale="utc")

    @cache_translation
    def to_datetime_end(self):
        # Docstring will be inherited. Property defined in properties.py
        return self.to_datetime_begin() + self.to_exposure_time()

    @cache_translation
    def to_boresight_rotation_angle(self):
        """Rotation angle: zero for the typical position angle of -90 deg."""
        posang = self._header["ESO TEL POSANG"]
        self._used_these_cards("ESO TEL POSANG")
        return Angle(-(posang + 90.) * u.deg)

    @cache_translation
    def to_boresight_airmass(self):
        """Mean of the airmass at the start and end of the exposure."""
        keys = [k for k in ("ESO TEL AIRM START", "ESO TEL AIRM END") if self.is_key_ok(k)]
        if not keys:
            return None
        self._used_these_cards(*keys)
        return sum(float(self._header[k]) for k in keys) / len(keys)

    @cache_translation
    def to_temperature(self):
        # Docstring will be inherited. Property defined in properties.py
        self._used_these_cards("ESO INS THERMAL AMB MEAN")
        return self._header["ESO INS THERMAL AMB MEAN"] * u.K

    @cache_translation
    def to_tracking_radec(self):
        # Docstring will be inherited. Property defined in properties.py
        # CASU's WCS has the same reference point for all detectors.
        return tracking_from_degree_headers(self, ("RADECSYS",), (("CRVAL1", "CRVAL2"),), unit=u.deg)

    @cache_translation
    def to_altaz_begin(self):
        """Telescope altitude and azimuth at the start of the exposure.

        ESO headers give the altitude (``ESO TEL ALT``) and an azimuth measured
        from south through west (``ESO TEL AZ``, S=0, W=90). Astropy measures
        azimuth from north through east, so 180 deg is added.
        """
        keys = ["ESO TEL ALT", "ESO TEL AZ"]
        if not self.are_keys_ok(keys):
            return None
        self._used_these_cards(*keys)
        alt = float(self._header["ESO TEL ALT"])
        az = (float(self._header["ESO TEL AZ"]) + 180.) % 360.
        return AltAz(az=az * u.deg, alt=alt * u.deg, obstime=self.to_datetime_begin(),
                     location=self.to_location())

    @cache_translation
    def to_physical_filter(self):
        """Filter name, e.g. ``VIRCAM-Ks``.

        Read from ``ESO INS FILT1 NAME`` (primary header) or ``FILTER``,
        falling back to the name of the flat used by CASU (``FLATCOR``).
        """
        for key in ("ESO INS FILT1 NAME", "FILTER"):
            if self.is_key_ok(key):
                self._used_these_cards(key)
                return "VIRCAM-{}".format(str(self._header[key]).strip())
        if self.is_key_ok("FLATCOR"):
            self._used_these_cards("FLATCOR")
            return "VIRCAM-{}".format(self._header["FLATCOR"].split("_")[0])
        return None

    @cache_translation
    def to_location(self):
        """VISTA's location, from the header or else the known coordinates.

        Unlike ``EarthLocation.of_site``, this needs no network access.
        """
        keys = ["ESO TEL GEOLAT", "ESO TEL GEOLON", "ESO TEL GEOELEV"]
        if self.are_keys_ok(keys):
            self._used_these_cards(*keys)
            lat, lon, height = (float(self._header[k]) for k in keys)
        else:
            lat, lon, height = VISTA_LATITUDE, VISTA_LONGITUDE, VISTA_ELEVATION
        return EarthLocation.from_geodetic(lon=lon * u.deg, lat=lat * u.deg, height=height * u.m)

    @cache_translation
    def to_exposure_id(self):
        """Exposure ID, the ESO exposure number (``ESO DET EXP NO``).

        Returns
        -------
        id : `int`
            ID of exposure.
        """
        self._used_these_cards("ESO DET EXP NO")
        return int(self._header["ESO DET EXP NO"])

    @cache_translation
    def to_observation_id(self):
        # Docstring will be inherited. Property defined in properties.py
        return str(self.to_exposure_id())

    @cache_translation
    def to_observation_counter(self):
        """Return the lifetime exposure number.

        Returns
        -------
        sequence : `int`
            The observation counter.
        """
        return self.to_exposure_id()

    @cache_translation
    def to_visit_id(self):
        # Docstring will be inherited. Property defined in properties.py
        return self.to_exposure_id()

    @cache_translation
    def to_detector_name(self):
        """Detector name, matching the camera definition: ``ccd1`` to ``ccd16``."""
        return "ccd{}".format(int(self._header["ESO DET CHIP NO"]))

    @cache_translation
    def to_observation_type(self):
        # Docstring will be inherited. Property defined in properties.py
        return "science"

    @cache_translation
    def to_detector_exposure_id(self):
        # Docstring will be inherited. Property defined in properties.py
        exposure_id = self.to_exposure_id()
        if exposure_id is None:
            return None
        return int("{:07d}{:02d}".format(exposure_id, self.to_detector_num()))

    @classmethod
    def determine_translatable_headers(cls, filename, primary=None):
        """Given a file return all the headers usable for metadata translation.

        VIRCAM files are multi-extension FITS with a primary header and each
        detector in a subsequent extension. Each detector header is merged
        with the primary header.

        Parameters
        ----------
        filename : `str`
            Path to a file in a format understood by this translator.
        primary : `dict`-like, optional
            The primary header obtained by the caller. This is sometimes
            already known, for example if a system is trying to bootstrap
            without already knowing what data is in the file. Will be
            merged with detector headers if supplied, else will be read
            from the file.

        Yields
        ------
        headers : iterator of `dict`-like
            Each detector header in turn. The supplied header will be merged
            with the contents of each detector header.
        """
        # Circular dependency so must defer import.
        from astro_metadata_translator.headers import merge_headers

        # Keep the file open while scanning all the HDUs.
        with fits.open(filename) as fits_file:
            if primary is None:
                primary = fits_file[0].header
            for hdu in fits_file[1:]:
                if "EXTNAME" not in hdu.header:
                    continue
                yield merge_headers([primary, hdu.header], mode="overwrite")
