export default function PersonRow({ student, children }) {
  return (
    <div className="person-row">
      <div className="person-row-info">
        <strong>{student.full_name}</strong>
        <span>{student.student_no}</span>
      </div>

      {children}
    </div>
  );
}