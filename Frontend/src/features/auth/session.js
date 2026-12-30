export function can(account, key) {
  return Array.isArray(account?.permissions) && account.permissions.includes(key);
}

export function canAssign(account, room) {
  const open = room?.is_open === true && room?.status !== "maintenance" && room?.status !== "closed";
  const available = (room?.available ?? ((room?.capacity ?? 0) - (room?.occupied ?? 0))) > 0;
  return can(account, "allocations.write") && open && available;
}

export function roleLabel(account) {
  if (!account) return "";
  if (account.role === "Administrator") return "Administrator";
  if (account.role === "Warden") return "Warden";
  if (account.role === "admin") return "Administrator";
  if (account.role === "warden") return "Warden";
  return account.role || "Staff";
}
