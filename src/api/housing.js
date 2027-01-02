import { request } from "./client.js";
import { queryString } from "./query.js";

const DEMO = makeDemo();

async function maybe(path, options) {
  try {
    return { ok: true, data: await request(path, options) };
  } catch (error) {
    return { ok: false, error };
  }
}

function clone(v) { return JSON.parse(JSON.stringify(v)); }
function pickPage(items, page = 1, size = 20) {
  const p = Math.max(1, Number(page) || 1);
  const s = Math.max(1, Number(size) || 20);
  const start = (p - 1) * s;
  return { count: items.length, next: start + s < items.length ? p + 1 : null, previous: p > 1 ? p - 1 : null, results: items.slice(start, start + s) };
}
function roomWithComputed(r) {
  const available = r.is_open ? Math.max(0, r.capacity - r.occupied) : 0;
  return { ...r, available, status: !r.is_open ? "maintenance" : (r.occupied >= r.capacity ? "full" : "available") };
}
function syncHostelSummary(hostelId) {
  const rooms = DEMO.rooms.filter((r) => r.hostel_id === hostelId);
  const h = DEMO.hostels.find((x) => x.id === hostelId);
  if (!h) return;
  h.room_count = rooms.length;
  h.unavailable_rooms = rooms.filter((r) => !r.is_open).length;
  h.usable_capacity = rooms.filter((r) => r.is_open).reduce((a, r) => a + r.capacity, 0);
  h.free_spaces = rooms.filter((r) => r.is_open).reduce((a, r) => a + Math.max(0, r.capacity - r.occupied), 0);
}
function computeSummary(rooms) {
  const totalBeds = rooms.reduce((a, r) => a + r.capacity, 0);
  const occupied = rooms.reduce((a, r) => a + r.occupied, 0);
  const closedBeds = rooms.filter((r) => !r.is_open).reduce((a, r) => a + r.capacity, 0);
  const usable = totalBeds - closedBeds;
  const available = rooms.filter((r) => r.is_open).reduce((a, r) => a + Math.max(0, r.capacity - r.occupied), 0);
  return { total_beds: totalBeds, occupied, available, closed_beds: closedBeds, usable_beds: usable, occupancy_percent: usable ? Math.round((occupied / usable) * 100) : null };
}

function makeDemo() {
  const hostels = [
    { id: 1, name: "Mahaweli Hall", code: "MH", room_count: 12, unavailable_rooms: 1, usable_capacity: 44, free_spaces: 14 },
    { id: 2, name: "Kelani Hall", code: "KH", room_count: 10, unavailable_rooms: 1, usable_capacity: 36, free_spaces: 5 },
  ];
  const rooms = [
    { id: 1, hostel_id: 1, hostel_name: "Mahaweli Hall", number: "201", floor: 2, capacity: 4, occupied: 4, is_open: true, residents: [{ id: 11, student_no: "ST-26-011", full_name: "Nimal Perera" }, { id: 12, student_no: "ST-26-012", full_name: "Arun Silva" }, { id: 13, student_no: "ST-26-013", full_name: "Sahan Dias" }, { id: 14, student_no: "ST-26-014", full_name: "Ruwan Jayasuriya" }] },
    { id: 2, hostel_id: 1, hostel_name: "Mahaweli Hall", number: "202", floor: 2, capacity: 4, occupied: 2, is_open: true, residents: [{ id: 15, student_no: "ST-26-015", full_name: "Ishan Fernando" }, { id: 16, student_no: "ST-26-016", full_name: "Kasun Bandara" }] },
    { id: 3, hostel_id: 1, hostel_name: "Mahaweli Hall", number: "203", floor: 2, capacity: 4, occupied: 4, is_open: true, residents: [{ id: 17, student_no: "ST-26-017", full_name: "Dinuka Weerasinghe" }, { id: 18, student_no: "ST-26-018", full_name: "Tharindu Mendis" }, { id: 19, student_no: "ST-26-019", full_name: "Chamath Peris" }, { id: 20, student_no: "ST-26-020", full_name: "Lahiru Senanayake" }] },
    { id: 4, hostel_id: 1, hostel_name: "Mahaweli Hall", number: "204", floor: 2, capacity: 4, occupied: 3, is_open: true, residents: [{ id: 21, student_no: "ST-26-021", full_name: "Amal Wickramasinghe" }, { id: 22, student_no: "ST-26-022", full_name: "Pradeep Kumara" }, { id: 23, student_no: "ST-26-023", full_name: "Nadeesha Rathnayake" }] },
    { id: 5, hostel_id: 1, hostel_name: "Mahaweli Hall", number: "205", floor: 2, capacity: 4, occupied: 1, is_open: true, residents: [{ id: 24, student_no: "ST-26-024", full_name: "Harsha Gunawardena" }] },
    { id: 6, hostel_id: 1, hostel_name: "Mahaweli Hall", number: "206", floor: 2, capacity: 4, occupied: 4, is_open: true, residents: [{ id: 25, student_no: "ST-26-025", full_name: "Supun Ekanayake" }, { id: 26, student_no: "ST-26-026", full_name: "Dilan Pathirana" }, { id: 27, student_no: "ST-26-027", full_name: "Mahesh Abeysekara" }, { id: 28, student_no: "ST-26-028", full_name: "Roshan Peiris" }] },
    { id: 7, hostel_id: 1, hostel_name: "Mahaweli Hall", number: "207", floor: 2, capacity: 4, occupied: 2, is_open: true, residents: [{ id: 29, student_no: "ST-26-029", full_name: "Janaka Samarasinghe" }, { id: 30, student_no: "ST-26-030", full_name: "Buddhika Ranasinghe" }] },
    { id: 8, hostel_id: 1, hostel_name: "Mahaweli Hall", number: "208", floor: 2, capacity: 4, occupied: 0, is_open: true, residents: [] },
    { id: 9, hostel_id: 1, hostel_name: "Mahaweli Hall", number: "209", floor: 2, capacity: 4, occupied: 3, is_open: true, residents: [{ id: 31, student_no: "ST-26-031", full_name: "Chamara Dissanayake" }, { id: 32, student_no: "ST-26-032", full_name: "Asela Karunaratne" }, { id: 33, student_no: "ST-26-033", full_name: "Pasan Liyanage" }] },
    { id: 10, hostel_id: 1, hostel_name: "Mahaweli Hall", number: "210", floor: 2, capacity: 4, occupied: 2, is_open: true, residents: [{ id: 34, student_no: "ST-26-034", full_name: "Gayan Herath" }, { id: 35, student_no: "ST-26-035", full_name: "Ramesh Wijesinghe" }] },
    { id: 11, hostel_id: 1, hostel_name: "Mahaweli Hall", number: "211", floor: 2, capacity: 4, occupied: 0, is_open: false, residents: [] },
    { id: 12, hostel_id: 1, hostel_name: "Mahaweli Hall", number: "212", floor: 2, capacity: 4, occupied: 4, is_open: true, residents: [{ id: 36, student_no: "ST-26-036", full_name: "Sujeewa Nanayakkara" }, { id: 37, student_no: "ST-26-037", full_name: "Udara Cooray" }, { id: 38, student_no: "ST-26-038", full_name: "Viraj Kodikara" }, { id: 39, student_no: "ST-26-039", full_name: "Thilina Mapatuna" }] },
    { id: 101, hostel_id: 2, hostel_name: "Kelani Hall", number: "101", floor: 1, capacity: 4, occupied: 3, is_open: true, residents: [{ id: 51, student_no: "ST-26-051", full_name: "Keshan Alwis" }, { id: 52, student_no: "ST-26-052", full_name: "Nuwan De Silva" }, { id: 53, student_no: "ST-26-053", full_name: "Pramod Jayalath" }] },
    { id: 102, hostel_id: 2, hostel_name: "Kelani Hall", number: "102", floor: 1, capacity: 4, occupied: 4, is_open: true, residents: [{ id: 54, student_no: "ST-26-054", full_name: "Sanjaya Rodrigo" }, { id: 55, student_no: "ST-26-055", full_name: "Isuru Madushan" }, { id: 56, student_no: "ST-26-056", full_name: "Lalith Perera" }, { id: 57, student_no: "ST-26-057", full_name: "Damith Silva" }] },
    { id: 103, hostel_id: 2, hostel_name: "Kelani Hall", number: "103", floor: 1, capacity: 4, occupied: 2, is_open: true, residents: [{ id: 58, student_no: "ST-26-058", full_name: "Ravindu Fernando" }, { id: 59, student_no: "ST-26-059", full_name: "Akila Bandara" }] },
  ];
  const students = [
    { id: 42, student_no: "ST-26-042", full_name: "Kavya Jayasinghe", is_active: true, current_allocation: null },
    { id: 43, student_no: "ST-26-043", full_name: "Mihiri Senarath", is_active: true, current_allocation: null },
    { id: 44, student_no: "ST-26-044", full_name: "Sajini Perera", is_active: true, current_allocation: null },
    { id: 45, student_no: "ST-26-045", full_name: "Tharushi Fernando", is_active: true, current_allocation: null },
    { id: 46, student_no: "ST-26-046", full_name: "Nethmi Silva", is_active: true, current_allocation: null },
    { id: 21, student_no: "ST-26-021", full_name: "Amal Wickramasinghe", is_active: true, current_allocation: { allocation_id: 501, hostel_id: 1, hostel_name: "Mahaweli Hall", room_id: 4, room_number: "204" } },
    { id: 22, student_no: "ST-26-022", full_name: "Pradeep Kumara", is_active: true, current_allocation: { allocation_id: 502, hostel_id: 1, hostel_name: "Mahaweli Hall", room_id: 4, room_number: "204" } },
    { id: 23, student_no: "ST-26-023", full_name: "Nadeesha Rathnayake", is_active: true, current_allocation: { allocation_id: 503, hostel_id: 1, hostel_name: "Mahaweli Hall", room_id: 4, room_number: "204" } },
  ];
  const allocations = [
    { id: 501, student_id: 21, student_no: "ST-26-021", student_name: "Amal Wickramasinghe", hostel_id: 1, hostel_name: "Mahaweli Hall", room_id: 4, room_number: "204", start_date: "2026-10-01", end_date: null, status: "active" },
    { id: 502, student_id: 22, student_no: "ST-26-022", student_name: "Pradeep Kumara", hostel_id: 1, hostel_name: "Mahaweli Hall", room_id: 4, room_number: "204", start_date: "2026-10-01", end_date: null, status: "active" },
    { id: 503, student_id: 23, student_no: "ST-26-023", student_name: "Nadeesha Rathnayake", hostel_id: 1, hostel_name: "Mahaweli Hall", room_id: 4, room_number: "204", start_date: "2026-10-01", end_date: null, status: "active" },
    { id: 401, student_id: 44, student_no: "ST-26-044", student_name: "Sajini Perera", hostel_id: 1, hostel_name: "Mahaweli Hall", room_id: 2, room_number: "202", start_date: "2026-09-10", end_date: "2026-10-05", status: "ended", end_reason: "checkout" },
  ];
  return { hostels, rooms, students, allocations, nextAllocId: 600, nextStudentId: 100, session: { id: 1, username: "warden.demo", full_name: "Demo Warden", role: "warden", permissions: ["housing.read", "students.write", "allocations.write"] } };
}

export async function getSession() {
  const res = await maybe("/auth/me/");
  if (res.ok) return res.data;
  return clone(DEMO.session);
}
export async function login(payload) {
  const res = await maybe("/auth/login/", { method: "POST", body: JSON.stringify(payload) });
  if (res.ok) return res.data;
  const username = String(payload?.username || "warden.demo").toLowerCase();
  const isAdmin = username.includes("admin");
  DEMO.session = { id: isAdmin ? 2 : 1, username, full_name: isAdmin ? "Demo Administrator" : "Demo Warden", role: isAdmin ? "admin" : "warden", permissions: isAdmin ? ["housing.read", "students.write", "allocations.write", "inventory.write", "records.delete"] : ["housing.read", "students.write", "allocations.write"] };
  return clone(DEMO.session);
}
export async function logout() {
  const res = await maybe("/auth/logout/", { method: "POST", body: JSON.stringify({}) });
  if (res.ok) return res.data;
  return null;
}

export async function getOverview() {
  const res = await maybe("/overview/");
  if (res.ok) return res.data;
  const rooms = DEMO.rooms;
  const activeStudents = DEMO.students.filter((s) => s.is_active).length;
  const needsRoom = DEMO.students.filter((s) => s.is_active && !s.current_allocation).length;
  const summary = { ...computeSummary(rooms), hostel_count: DEMO.hostels.length, active_students: activeStudents, needs_room: needsRoom };
  return { summary, hostels: clone(DEMO.hostels), recent_allocations: clone(DEMO.allocations.filter(a => a.status === "active").slice(-3).reverse()) };
}

export async function getHostels(params = {}) {
  const res = await maybe(`/hostels/${queryString(params)}`);
  if (res.ok) return res.data;
  const q = String(params.q || "").trim().toLowerCase();
  let items = DEMO.hostels.map((h) => { syncHostelSummary(h.id); return clone(h); });
  if (q) items = items.filter((h) => h.name.toLowerCase().includes(q) || h.code.toLowerCase().includes(q));
  return pickPage(items, params.page || 1, params.page_size || 20);
}

export async function getRooms(params = {}) {
  const res = await maybe(`/rooms/${queryString(params)}`);
  if (res.ok) return res.data;
  let items = DEMO.rooms.filter((r) => String(r.hostel_id) === String(params.hostel_id || 1));
  if (params.floor !== undefined && params.floor !== "" && params.floor !== null) items = items.filter((r) => String(r.floor) === String(params.floor));
  if (params.status === "available") items = items.filter((r) => r.is_open && r.occupied < r.capacity);
  if (params.status === "full") items = items.filter((r) => r.is_open && r.occupied >= r.capacity);
  if (params.status === "maintenance" || params.status === "closed") items = items.filter((r) => !r.is_open);
  const summarySource = DEMO.rooms.filter((r) => String(r.hostel_id) === String(params.hostel_id || 1) && (params.floor === undefined || params.floor === "" ? true : String(r.floor) === String(params.floor)));
  const summary = computeSummary(summarySource);
  const status_counts = {
    all: summarySource.length,
    available: summarySource.filter((r) => r.is_open && r.occupied < r.capacity).length,
    full: summarySource.filter((r) => r.is_open && r.occupied >= r.capacity).length,
    maintenance: summarySource.filter((r) => !r.is_open).length,
  };
  return { summary, status_counts, ...pickPage(items.map(roomWithComputed), params.page || 1, params.page_size || 20) };
}

export async function getRoom(id) {
  const res = await maybe(`/rooms/${id}/`);
  if (res.ok) return res.data;
  const room = DEMO.rooms.find((r) => String(r.id) === String(id));
  if (!room) throw Object.assign(new Error("Room not found."), { status: 404 });
  const out = roomWithComputed(clone(room));
  out.residents_page = { count: out.residents.length, next: null, previous: null, results: out.residents };
  return out;
}

export async function getStudents(params = {}, { strict = false } = {}) {
  if (strict) {
    return request(`/students/${queryString(params)}`);
  }

  const res = await maybe(`/students/${queryString(params)}`);
  if (res.ok) return res.data;

  let items = clone(DEMO.students);
  const q = String(params.q || "").trim().toLowerCase();

  if (q) {
    items = items.filter(
      (s) =>
        s.full_name.toLowerCase().includes(q) ||
        s.student_no.toLowerCase().includes(q)
    );
  }

  if (params.assigned === "false" || params.assigned === false) {
    items = items.filter((s) => !s.current_allocation);
  }

  if (params.assigned === "true" || params.assigned === true) {
    items = items.filter((s) => !!s.current_allocation);
  }

  if (params.is_active !== undefined && params.is_active !== "") {
    const want = String(params.is_active) === "true";
    items = items.filter((s) => s.is_active === want);
  }

  return pickPage(items, params.page || 1, params.page_size || 20);
}

export async function getStudent(id, { strict = false } = {}) {
  if (strict) {
    return request(`/students/${id}/`);
  }

  const res = await maybe(`/students/${id}/`);
  if (res.ok) return res.data;

  const s = DEMO.students.find((x) => String(x.id) === String(id));

  if (!s) {
    throw Object.assign(new Error("Student not found."), { status: 404 });
  }

  return clone(s);
}

export async function createStudent(payload, { strict = false } = {}) {
  if (strict) {
    return request("/students/", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  const res = await maybe("/students/", {
    method: "POST",
    body: JSON.stringify(payload),
  });

  if (res.ok) return res.data;

  const s = {
    id: ++DEMO.nextStudentId,
    student_no: payload.student_no,
    full_name: payload.full_name,
    is_active: true,
    current_allocation: null,
  };

  DEMO.students.unshift(s);

  return clone(s);
}

export async function updateStudent(id, payload) {
  return request(`/students/${id}/`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function deleteStudent(id) {
  return request(`/students/${id}/`, {
    method: "DELETE",
  });
}

export async function getAllocations(params = {}) {
  const res = await maybe(`/allocations/${queryString(params)}`);
  if (res.ok) return res.data;
  let items = clone(DEMO.allocations);
  const status = params.status || "active";
  if (status) items = items.filter((a) => a.status === status);
  const q = String(params.q || "").trim().toLowerCase();
  if (q) items = items.filter((a) => a.student_name.toLowerCase().includes(q) || a.student_no.toLowerCase().includes(q) || a.room_number.toLowerCase().includes(q));
  if (params.hostel_id) items = items.filter((a) => String(a.hostel_id) === String(params.hostel_id));
  return pickPage(items.sort((a,b) => b.id - a.id), params.page || 1, params.page_size || 20);
}

export async function getAllocation(id) {
  const res = await maybe(`/allocations/${id}/`);
  if (res.ok) return res.data;
  const a = DEMO.allocations.find((x) => String(x.id) === String(id));
  if (!a) throw Object.assign(new Error("Allocation not found."), { status: 404 });
  return clone(a);
}

export async function assign(studentId, roomId) {
  const res = await maybe("/allocations/", { method: "POST", body: JSON.stringify({ student_id: studentId, room_id: roomId }) });
  if (res.ok) return res.data;
  const student = DEMO.students.find((s) => String(s.id) === String(studentId));
  const room = DEMO.rooms.find((r) => String(r.id) === String(roomId));
  if (!student || !room) throw Object.assign(new Error("Not found."), { status: 404 });
  if (!student.is_active) throw Object.assign(new Error("Student is inactive."), { status: 409, payload: { code: "student_inactive" } });
  if (student.current_allocation) throw Object.assign(new Error("Student already allocated."), { status: 409, payload: { code: "student_already_allocated" } });
  if (!room.is_open) throw Object.assign(new Error("Room is closed."), { status: 409, payload: { code: "room_closed" } });
  if (room.occupied >= room.capacity) throw Object.assign(new Error("Room is full."), { status: 409, payload: { code: "room_full" } });
  room.occupied += 1;
  room.residents.push({ id: student.id, student_no: student.student_no, full_name: student.full_name });
  const allocation = { id: ++DEMO.nextAllocId, student_id: student.id, student_no: student.student_no, student_name: student.full_name, hostel_id: room.hostel_id, hostel_name: room.hostel_name, room_id: room.id, room_number: room.number, start_date: "2026-12-27", end_date: null, status: "active" };
  student.current_allocation = { allocation_id: allocation.id, hostel_id: room.hostel_id, hostel_name: room.hostel_name, room_id: room.id, room_number: room.number };
  DEMO.allocations.unshift(allocation);
  syncHostelSummary(room.hostel_id);
  return { allocation: clone(allocation), room: roomWithComputed(clone(room)) };
}

export async function transfer(allocationId, roomId) {
  const res = await maybe(`/allocations/${allocationId}/transfer/`, { method: "POST", body: JSON.stringify({ room_id: roomId }) });
  if (res.ok) return res.data;
  const current = DEMO.allocations.find((a) => String(a.id) === String(allocationId) && a.status === "active");
  if (!current) throw Object.assign(new Error("Allocation not found."), { status: 404, payload: { code: "allocation_ended" } });
  const source = DEMO.rooms.find((r) => r.id === current.room_id);
  const dest = DEMO.rooms.find((r) => String(r.id) === String(roomId));
  const student = DEMO.students.find((s) => s.id === current.student_id);
  if (!dest || !source || !student) throw Object.assign(new Error("Not found."), { status: 404 });
  if (!dest.is_open) throw Object.assign(new Error("Room is closed."), { status: 409, payload: { code: "room_closed" } });
  if (dest.occupied >= dest.capacity) throw Object.assign(new Error("Room is full."), { status: 409, payload: { code: "room_full" } });
  current.status = "ended"; current.end_date = "2026-12-27"; current.end_reason = "transfer";
  source.occupied = Math.max(0, source.occupied - 1);
  source.residents = source.residents.filter((r) => r.id !== student.id);
  dest.occupied += 1;
  dest.residents.push({ id: student.id, student_no: student.student_no, full_name: student.full_name });
  const allocation = { id: ++DEMO.nextAllocId, student_id: student.id, student_no: student.student_no, student_name: student.full_name, hostel_id: dest.hostel_id, hostel_name: dest.hostel_name, room_id: dest.id, room_number: dest.number, start_date: "2026-12-27", end_date: null, status: "active" };
  DEMO.allocations.unshift(allocation);
  student.current_allocation = { allocation_id: allocation.id, hostel_id: dest.hostel_id, hostel_name: dest.hostel_name, room_id: dest.id, room_number: dest.number };
  syncHostelSummary(source.hostel_id); syncHostelSummary(dest.hostel_id);
  return { previous: clone(current), allocation: clone(allocation), rooms: [roomWithComputed(clone(source)), roomWithComputed(clone(dest))] };
}

export async function checkout(allocationId) {
  const res = await maybe(`/allocations/${allocationId}/checkout/`, { method: "POST", body: JSON.stringify({}) });
  if (res.ok) return res.data;
  const current = DEMO.allocations.find((a) => String(a.id) === String(allocationId) && a.status === "active");
  if (!current) throw Object.assign(new Error("Allocation already ended."), { status: 409, payload: { code: "allocation_ended" } });
  const room = DEMO.rooms.find((r) => r.id === current.room_id);
  const student = DEMO.students.find((s) => s.id === current.student_id);
  current.status = "ended"; current.end_date = "2026-12-27"; current.end_reason = "checkout";
  if (room) { room.occupied = Math.max(0, room.occupied - 1); room.residents = room.residents.filter((r) => r.id !== current.student_id); syncHostelSummary(room.hostel_id); }
  if (student) student.current_allocation = null;
  return { allocation: clone(current), room: room ? roomWithComputed(clone(room)) : null };
}
