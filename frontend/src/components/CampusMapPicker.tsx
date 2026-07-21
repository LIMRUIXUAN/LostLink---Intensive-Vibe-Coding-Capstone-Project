"use client";

import { KeyboardEvent, useEffect, useMemo, useRef, useState } from "react";
import { campusPlaceById, extractPrivateLocationDetail, extractPrivateSearchDetail, filterCampusPlaces, publicPlaceQuery, type CampusPlace } from "@/lib/campusDirectory";
import { Icon } from "./ui";

type Coordinates = { lat: number; lng: number };
type MapInstance = {
  setCenter: (position: Coordinates) => void;
  setZoom: (zoom: number) => void;
  addListener: (event: string, handler: (event: { latLng?: { toJSON: () => Coordinates } }) => void) => void;
};
type MarkerInstance = { setPosition: (position: Coordinates) => void; setMap: (map: MapInstance | null) => void };
type GooglePlace = {
  displayName?: string;
  formattedAddress?: string;
  location?: { toJSON: () => Coordinates };
  fetchFields: (request: { fields: string[] }) => Promise<void>;
};
type GooglePlacePrediction = { text: { toString: () => string }; toPlace: () => GooglePlace };
type GooglePlaceSuggestion = { placePrediction?: GooglePlacePrediction };
type PlacesLibrary = {
  AutocompleteSessionToken: new () => unknown;
  AutocompleteSuggestion: {
    fetchAutocompleteSuggestions: (request: { input: string; sessionToken: unknown; locationBias?: { center: Coordinates; radius: number }; region?: string }) => Promise<{ suggestions: GooglePlaceSuggestion[] }>;
  };
};
type MapsNamespace = {
  Map: new (element: HTMLElement, options: { center: Coordinates; zoom: number; mapTypeControl: boolean; streetViewControl: boolean; fullscreenControl: boolean; clickableIcons: boolean }) => MapInstance;
  Marker: new (options: { map: MapInstance; position?: Coordinates }) => MarkerInstance;
  importLibrary?: (library: "places") => Promise<PlacesLibrary>;
};
type PickerSuggestion =
  | { source: "campus"; id: string; label: string; detail: string; place: CampusPlace }
  | { source: "google"; id: string; label: string; detail: string; prediction: GooglePlacePrediction };

declare global {
  interface Window {
    google?: { maps?: MapsNamespace };
    __lostlinkGoogleMapsReady?: () => void;
  }
}

let mapsPromise: Promise<MapsNamespace> | null = null;

function loadGoogleMaps(apiKey: string): Promise<MapsNamespace> {
  if (window.google?.maps) return Promise.resolve(window.google.maps);
  if (mapsPromise) return mapsPromise;

  mapsPromise = new Promise((resolve, reject) => {
    const loadedScript = document.querySelector<HTMLScriptElement>('script[data-lostlink-google-maps="true"]');
    const complete = () => {
      if (window.google?.maps?.Map) {
        resolve(window.google.maps);
      } else {
        mapsPromise = null;
        reject(new Error("Google Maps loaded without the Maps JavaScript API."));
      }
    };
    window.__lostlinkGoogleMapsReady = complete;
    if (loadedScript) {
      if (window.google?.maps?.Map) {
        complete();
        return;
      }
      loadedScript.addEventListener("error", () => {
        mapsPromise = null;
        reject(new Error("Google Maps could not be loaded."));
      }, { once: true });
      return;
    }

    const script = document.createElement("script");
    script.dataset.lostlinkGoogleMaps = "true";
    script.async = true;
    script.src = `https://maps.googleapis.com/maps/api/js?${new URLSearchParams({ key: apiKey, v: "weekly", libraries: "places", loading: "async", callback: "__lostlinkGoogleMapsReady", auth_referrer_policy: "origin", region: "MY" })}`;
    script.onerror = () => {
      mapsPromise = null;
      reject(new Error("Google Maps could not be loaded. Check the API key and referrer restrictions."));
    };
    document.head.appendChild(script);
  });
  return mapsPromise;
}

const initialCenter: Coordinates = {
  lat: Number(process.env.NEXT_PUBLIC_CAMPUS_MAP_LAT ?? "3.1201"),
  lng: Number(process.env.NEXT_PUBLIC_CAMPUS_MAP_LNG ?? "101.6538"),
};
const initialZoom = Number(process.env.NEXT_PUBLIC_CAMPUS_MAP_ZOOM ?? "15");

function approximatePoint(point: Coordinates): Coordinates {
  return { lat: Math.round(point.lat * 1000) / 1000, lng: Math.round(point.lng * 1000) / 1000 };
}

type CampusMapPickerProps = {
  value: string;
  selectedPlaceId: string;
  specificDetail: string;
  onChange: (value: string) => void;
  onSelectionChange: (placeId: string) => void;
  onSpecificDetailChange: (value: string) => void;
};

export function CampusMapPicker({ value, selectedPlaceId, specificDetail, onChange, onSelectionChange, onSpecificDetailChange }: CampusMapPickerProps) {
  const apiKey = process.env.NEXT_PUBLIC_GOOGLE_MAPS_API_KEY;
  const mapElement = useRef<HTMLDivElement | null>(null);
  const map = useRef<MapInstance | null>(null);
  const marker = useRef<MarkerInstance | null>(null);
  const mapsApi = useRef<MapsNamespace | null>(null);
  const placesSession = useRef<unknown>(null);
  const centeredPlaceId = useRef("");
  const closeSuggestionsTimer = useRef<number | null>(null);
  const [ready, setReady] = useState(false);
  const [message, setMessage] = useState("Type any public place name. LostLink will suggest campus matches and live Google places.");
  const [mapError, setMapError] = useState("");
  const [placeSearchError, setPlaceSearchError] = useState("");
  const [suggestionsOpen, setSuggestionsOpen] = useState(false);
  const [activeSuggestion, setActiveSuggestion] = useState(0);
  const [googleSuggestions, setGoogleSuggestions] = useState<PickerSuggestion[]>([]);
  const [isSearchingGoogle, setIsSearchingGoogle] = useState(false);
  const localSuggestions = useMemo<PickerSuggestion[]>(() => filterCampusPlaces(value).map((place) => ({ source: "campus", id: place.id, label: place.label, detail: place.areaLabel, place })), [value]);
  const publicQuery = useMemo(() => publicPlaceQuery(value), [value]);
  const suggestions = useMemo(() => {
    const seen = new Set(localSuggestions.map((suggestion) => suggestion.label.toLocaleLowerCase()));
    return [...localSuggestions, ...googleSuggestions.filter((suggestion) => !seen.has(suggestion.label.toLocaleLowerCase()))];
  }, [googleSuggestions, localSuggestions]);
  const configurationError = !apiKey ? "Google Maps is not configured. Add NEXT_PUBLIC_GOOGLE_MAPS_API_KEY or GOOGLE_MAP_API_KEY to the repository-root .env, then restart the frontend." : "";
  const visibleMapError = configurationError || mapError;

  useEffect(() => {
    if (!apiKey || !mapElement.current) return;

    let cancelled = false;
    void loadGoogleMaps(apiKey).then((maps) => {
      if (cancelled || !mapElement.current) return;
      mapsApi.current = maps;
      const instance = new maps.Map(mapElement.current, {
        center: initialCenter,
        zoom: initialZoom,
        mapTypeControl: false,
        streetViewControl: false,
        fullscreenControl: false,
        clickableIcons: false,
      });
      map.current = instance;
      marker.current = new maps.Marker({ map: instance });
      instance.addListener("click", (event) => {
        const point = event.latLng?.toJSON();
        if (!point || !marker.current) return;
        marker.current.setPosition(point);
        setMessage("Approximate point selected. The map pin is not submitted, and your block or room detail is never sent to Google.");
      });
      setReady(true);
    }).catch((error: unknown) => {
      if (!cancelled) setMapError(error instanceof Error ? error.message : "Google Maps could not be loaded.");
    });

    return () => {
      cancelled = true;
      marker.current?.setMap(null);
    };
  }, [apiKey]);

  useEffect(() => {
    const selectedPlace = campusPlaceById(selectedPlaceId);
    if (!ready || !selectedPlace || !map.current || !marker.current || centeredPlaceId.current === selectedPlace.id) return;

    centeredPlaceId.current = selectedPlace.id;
    map.current.setCenter(selectedPlace.mapCenter);
    map.current.setZoom(16);
    marker.current.setPosition(selectedPlace.mapCenter);
    setMessage(`${selectedPlace.label} is selected. The map uses only this approximate campus area, while block and room details stay private.`);
  }, [ready, selectedPlaceId]);

  useEffect(() => {
    if (!ready || publicQuery.length < 3 || !mapsApi.current?.importLibrary) return;

    let cancelled = false;
    const timer = window.setTimeout(() => {
      void (async () => {
        setIsSearchingGoogle(true);
        try {
          const places = await mapsApi.current!.importLibrary!("places");
          if (!placesSession.current) placesSession.current = new places.AutocompleteSessionToken();
          const response = await places.AutocompleteSuggestion.fetchAutocompleteSuggestions({
            input: publicQuery,
            sessionToken: placesSession.current,
            locationBias: { center: initialCenter, radius: 5000 },
            region: "my",
          });
          if (cancelled) return;
          setGoogleSuggestions(response.suggestions.flatMap((suggestion, index) => {
            const prediction = suggestion.placePrediction;
            return prediction ? [{ source: "google" as const, id: `google-${index}-${prediction.text.toString()}`, label: prediction.text.toString(), detail: "Google place result", prediction }] : [];
          }));
        } catch {
          if (!cancelled) setPlaceSearchError("Live Google place search is unavailable for this key. Campus matches are still available.");
        } finally {
          if (!cancelled) setIsSearchingGoogle(false);
        }
      })();
    }, 280);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [publicQuery, ready]);

  function selectCampusPlace(place: CampusPlace) {
    const rememberedDetail = extractPrivateLocationDetail(value, place);
    onChange(place.label);
    onSelectionChange(place.id);
    if (!specificDetail.trim() && rememberedDetail) onSpecificDetailChange(rememberedDetail);
    setActiveSuggestion(0);
    setSuggestionsOpen(false);
  }

  async function selectGooglePlace(suggestion: Extract<PickerSuggestion, { source: "google" }>) {
    const rememberedDetail = extractPrivateSearchDetail(value, publicQuery);
    setSuggestionsOpen(false);
    setPlaceSearchError("");
    try {
      const place = suggestion.prediction.toPlace();
      await place.fetchFields({ fields: ["displayName", "location"] });
      const label = place.displayName || suggestion.label;
      const point = place.location?.toJSON();
      onChange(label);
      onSelectionChange(`google:${suggestion.id}`);
      if (!specificDetail.trim() && rememberedDetail) onSpecificDetailChange(rememberedDetail);
      if (point && map.current && marker.current) {
        const approximate = approximatePoint(point);
        map.current.setCenter(approximate);
        map.current.setZoom(16);
        marker.current.setPosition(approximate);
      }
      placesSession.current = null;
      setGoogleSuggestions([]);
      setMessage(`${label} is selected. The map shows only an approximate area, and detailed wording stays private.`);
    } catch {
      setPlaceSearchError("We could not load that place. Choose a campus match or try a different public place name.");
    }
  }

  function selectSuggestion(suggestion: PickerSuggestion) {
    if (suggestion.source === "campus") {
      selectCampusPlace(suggestion.place);
    } else {
      void selectGooglePlace(suggestion);
    }
  }

  function changeCampusPlace(nextValue: string) {
    onChange(nextValue);
    onSelectionChange("");
    setGoogleSuggestions([]);
    setPlaceSearchError("");
    setActiveSuggestion(0);
    setSuggestionsOpen(true);
  }

  function onCampusKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === "ArrowDown") {
      event.preventDefault();
      setSuggestionsOpen(true);
      setActiveSuggestion((index) => Math.min(index + 1, Math.max(suggestions.length - 1, 0)));
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      setSuggestionsOpen(true);
      setActiveSuggestion((index) => Math.max(index - 1, 0));
    } else if (event.key === "Enter" && suggestionsOpen && suggestions[activeSuggestion]) {
      event.preventDefault();
      selectSuggestion(suggestions[activeSuggestion]);
    } else if (event.key === "Escape") {
      setSuggestionsOpen(false);
    }
  }

  function onCampusBlur() {
    closeSuggestionsTimer.current = window.setTimeout(() => setSuggestionsOpen(false), 120);
  }

  function onCampusFocus() {
    if (closeSuggestionsTimer.current) window.clearTimeout(closeSuggestionsTimer.current);
    setSuggestionsOpen(true);
  }

  const activeOptionId = suggestions[activeSuggestion] ? `campus-option-${suggestions[activeSuggestion].id}` : undefined;
  const selectedLabel = selectedPlaceId.startsWith("google:") ? "Public place selected" : "Campus area selected";

  return <div className="campus-map-picker">
    <div className="campus-combobox">
      <div className="location-input-wrap">
        <Icon name="map" size={19} />
        <input
          required
          role="combobox"
          value={value}
          placeholder="Search a place, building, block, or landmark"
          aria-autocomplete="list"
          aria-controls="campus-place-suggestions"
          aria-expanded={suggestionsOpen}
          aria-activedescendant={suggestionsOpen ? activeOptionId : undefined}
          aria-describedby="campus-map-help campus-map-status"
          aria-invalid={Boolean(value && !selectedPlaceId)}
          onChange={(event) => changeCampusPlace(event.target.value)}
          onKeyDown={onCampusKeyDown}
          onFocus={onCampusFocus}
          onBlur={onCampusBlur}
        />
        {selectedPlaceId && <span className="campus-selection-check" aria-label={selectedLabel}><Icon name="check" size={16} /></span>}
      </div>
      {suggestionsOpen && <div id="campus-place-suggestions" className="campus-suggestions" role="listbox" aria-label="Matching places">
        {localSuggestions.length > 0 && <p className="campus-suggestions-title">Campus matches</p>}
        {localSuggestions.map((suggestion) => <SuggestionButton key={suggestion.id} suggestion={suggestion} active={suggestions.indexOf(suggestion) === activeSuggestion} selected={suggestion.id === selectedPlaceId} onSelect={selectSuggestion} />)}
        {googleSuggestions.length > 0 && <p className="campus-suggestions-title campus-google-title">More matching places from Google</p>}
        {googleSuggestions.map((suggestion) => <SuggestionButton key={suggestion.id} suggestion={suggestion} active={suggestions.indexOf(suggestion) === activeSuggestion} selected={suggestion.id === selectedPlaceId} onSelect={selectSuggestion} />)}
        {isSearchingGoogle && <p className="campus-suggestions-empty">Searching public places…</p>}
        {!suggestions.length && !isSearchingGoogle && <p className="campus-suggestions-empty">Try a faculty, building, library, landmark, or public place name.</p>}
        {placeSearchError && <p className="campus-place-error" role="status">{placeSearchError}</p>}
      </div>}
    </div>

    <label className="campus-private-detail">
      <span><Icon name="lock" size={16} />Specific on-campus detail, optional</span>
      <input value={specificDetail} maxLength={300} placeholder="Example: Block C, Level 2, outside the lift" onChange={(event) => onSpecificDetailChange(event.target.value)} />
      <small>Block, floor, room, personal contacts, and similar detail stay here. They are not used for Google place search or shown on the map.</small>
    </label>

    <div className="map-caption"><strong>Approximate map area</strong><small>Campus matches use approved centers. Google selections are rounded to an approximate area before the map moves.</small></div>
    <div className="map-canvas-wrap">
      <div ref={mapElement} className="map-canvas" aria-label="Interactive approximate campus map" />
      {!ready && !visibleMapError && <div className="map-overlay" role="status"><Icon name="schedule" size={19} />Loading Google Maps…</div>}
      {visibleMapError && <div className="map-overlay map-overlay-error" role="alert"><Icon name="alert" size={19} />{visibleMapError}</div>}
    </div>
    <small id="campus-map-help">LostLink searches Google only with the public place part of your text. Select one result before continuing. LostLink does not submit map coordinates.</small>
    <p id="campus-map-status" className="map-status" role="status">{message}</p>
  </div>;
}

function SuggestionButton({ suggestion, active, selected, onSelect }: { suggestion: PickerSuggestion; active: boolean; selected: boolean; onSelect: (suggestion: PickerSuggestion) => void }) {
  return <button
    id={`campus-option-${suggestion.id}`}
    className={`campus-suggestion ${active ? "active" : ""} ${selected ? "selected" : ""}`}
    role="option"
    type="button"
    aria-selected={selected}
    onMouseDown={(event) => event.preventDefault()}
    onClick={() => onSelect(suggestion)}
  >
    <Icon name="map" size={18} />
    <span><strong>{suggestion.label}</strong><small>{suggestion.detail}</small></span>
    {selected ? <Icon name="check" size={18} /> : <Icon name="arrow_forward" size={17} />}
  </button>;
}
