export type CampusPlace = {
  id: string;
  label: string;
  areaLabel: string;
  mapCenter: { lat: number; lng: number };
  aliases: readonly string[];
};

// Starter directory for the current Universiti Malaya demo. Campus operations
// should replace these with their approved places before real deployment.
// mapCenter deliberately identifies an approximate area only, never rooms,
// blocks, entrances, or report-specific details. This keeps selected places
// out of Google geocoding requests and works when only Maps JavaScript API is enabled.
export const campusPlaces: readonly CampusPlace[] = [
  {
    id: "fsktm",
    label: "FSKTM, Universiti Malaya",
    areaLabel: "Faculty of Computer Science and Information Technology",
    mapCenter: { lat: 3.1206, lng: 101.6571 },
    aliases: ["fsktm", "faculty of computer science", "computer science", "faculty of computing", "computing", "universiti malaya"],
  },
  {
    id: "um-main-campus",
    label: "Universiti Malaya main campus",
    areaLabel: "Kuala Lumpur campus area",
    mapCenter: { lat: 3.1201, lng: 101.6538 },
    aliases: ["um", "university malaya", "main campus"],
  },
  {
    id: "um-library",
    label: "Universiti Malaya Library",
    areaLabel: "Library area",
    mapCenter: { lat: 3.1188, lng: 101.6562 },
    aliases: ["library", "perpustakaan", "university library"],
  },
  {
    id: "student-union",
    label: "Student Union, Universiti Malaya",
    areaLabel: "Student Union area",
    mapCenter: { lat: 3.1214, lng: 101.6519 },
    aliases: ["student union", "union"],
  },
  {
    id: "sports-centre",
    label: "Sports Centre, Universiti Malaya",
    areaLabel: "Recreation and sports area",
    mapCenter: { lat: 3.1152, lng: 101.6533 },
    aliases: ["sports", "recreation", "gym"],
  },
  {
    id: "campus-security",
    label: "Campus Security, Universiti Malaya",
    areaLabel: "Campus security area",
    mapCenter: { lat: 3.1223, lng: 101.6507 },
    aliases: ["security", "guard house", "security desk"],
  },
];

function normalized(value: string) {
  return value.normalize("NFKD").toLocaleLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ").trim();
}

export function campusPlaceById(id: string) {
  return campusPlaces.find((place) => place.id === id);
}

const ignoredSearchWords = new Set(["a", "an", "at", "by", "floor", "for", "from", "in", "inside", "level", "near", "of", "on", "outside", "room", "the", "to", "with"]);

function searchableTokens(place: CampusPlace) {
  return new Set(normalized([place.label, place.areaLabel, ...place.aliases].join(" ")).split(/\s+/).filter(Boolean));
}

function meaningfulTerms(query: string) {
  return normalized(query).split(/\s+/).filter((term) => term.length > 1 && !ignoredSearchWords.has(term));
}

export function filterCampusPlaces(query: string, limit = 6) {
  const queryText = normalized(query);
  const terms = meaningfulTerms(query);
  if (!terms.length) return campusPlaces.slice(0, limit);

  return campusPlaces
    .map((place) => {
      const tokens = searchableTokens(place);
      const phraseScore = [place.label, ...place.aliases].reduce((score, alias) => queryText.includes(normalized(alias)) ? score + normalized(alias).length * 10 : score, 0);
      const tokenScore = terms.reduce((score, term) => score + (tokens.has(term) ? 8 : Array.from(tokens).some((token) => token.startsWith(term) || term.startsWith(token)) ? 3 : 0), 0);
      return { place, score: phraseScore + tokenScore };
    })
    .filter((entry) => entry.score > 0)
    .sort((left, right) => right.score - left.score || left.place.label.localeCompare(right.place.label))
    .slice(0, limit)
    .map((entry) => entry.place);
}

function escapeForRegExp(value: string) {
  return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

const privatePlaceBoundary = /\b(block|blok|floor|tingkat|level|aras|room|bilik|unit|suite|entrance|gate|near|inside|outside|beside|opposite)\b/i;
const phoneOrEmail = /(?:\+?\d[\d\s()-]{6,}\d)|(?:[\w.+-]+@[\w.-]+\.[A-Za-z]{2,})/g;

export function publicPlaceQuery(value: string) {
  const withoutPersonalData = value.replace(phoneOrEmail, " ");
  const boundary = withoutPersonalData.search(privatePlaceBoundary);
  return (boundary >= 0 ? withoutPersonalData.slice(0, boundary) : withoutPersonalData).replace(/[,_/|]+/g, " ").replace(/\s{2,}/g, " ").trim().slice(0, 120);
}

export function extractPrivateSearchDetail(value: string, publicQuery: string) {
  if (!publicQuery.trim()) return "";
  return value.replace(new RegExp(escapeForRegExp(publicQuery), "i"), " ").replace(/[,_/|]+/g, " ").replace(/\s{2,}/g, " ").trim();
}

export function extractPrivateLocationDetail(value: string, place: CampusPlace) {
  let remaining = value;
  for (const phrase of [place.label, ...place.aliases].sort((left, right) => right.length - left.length)) {
    if (phrase.length < 3) continue;
    remaining = remaining.replace(new RegExp(escapeForRegExp(phrase), "ig"), " ");
  }
  return remaining.replace(/[,_/|]+/g, " ").replace(/\s{2,}/g, " ").trim();
}
