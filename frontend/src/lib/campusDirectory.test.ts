import { campusPlaceById, extractPrivateLocationDetail, extractPrivateSearchDetail, filterCampusPlaces, publicPlaceQuery } from "./campusDirectory";

test("filters approved campus places without querying Google", () => {
  expect(filterCampusPlaces("computer science").map((place) => place.id)).toContain("fsktm");
  expect(filterCampusPlaces("FSKTM Block C Level 2").map((place) => place.id)).toContain("fsktm");
  expect(filterCampusPlaces("zqxx44")).toEqual([]);
});

test("keeps an approved approximate map center separate from a detailed campus note", () => {
  const place = campusPlaceById("fsktm");
  expect(place?.label).toBe("FSKTM, Universiti Malaya");
  expect(place?.mapCenter).toEqual({ lat: 3.1206, lng: 101.6571 });
});

test("moves only the unmatched part of natural location text into the private detail", () => {
  const place = campusPlaceById("fsktm");
  expect(place).toBeDefined();
  expect(extractPrivateLocationDetail("FSKTM, Block C, Level 2, outside the lift", place!)).toBe("Block C Level 2 outside the lift");
});

test("removes private detail and contact data before a public place search", () => {
  const typed = "FASS UM Block C Level 2, near the lift, +60 12 345 6789";
  expect(publicPlaceQuery(typed)).toBe("FASS UM");
  expect(extractPrivateSearchDetail(typed, "FASS UM")).toBe("Block C Level 2 near the lift +60 12 345 6789");
});
