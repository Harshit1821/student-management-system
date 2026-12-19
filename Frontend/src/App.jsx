import { useEffect, useState } from "react";
import axios from "axios";
import "./App.css";

const API_URL = "http://127.0.0.1:8000/students";

const emptyForm = {
  id: "",
  name: "",
  course: "",
};

function getErrorMessage(error) {
  return (
    error.response?.data?.detail ||
    error.message ||
    "An unexpected error occurred."
  );
}

function App() {
  const [students, setStudents] = useState([]);
  const [form, setForm] = useState(emptyForm);
  const [editingId, setEditingId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  // GET: Fetch students when the page loads
  useEffect(() => {
    let active = true;

    async function loadStudents() {
      try {
        console.log("Fetching students...");

        const response = await axios.get(API_URL);

        if (active) {
          console.log("Fetched Students:", response.data);
          setStudents(response.data);
          setError("");
        }
      } catch (requestError) {
        if (active) {
          console.error("Fetch Error:", requestError);
          setError(getErrorMessage(requestError));
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    loadStudents();

    return () => {
      active = false;
    };
  }, []);

  // Refresh student list after add or update
  async function fetchStudents() {
    try {
      const response = await axios.get(API_URL);
      setStudents(response.data);
      setError("");
    } catch (requestError) {
      console.error("Fetch Error:", requestError);
      setError(getErrorMessage(requestError));
    }
  }

  // Track user input live
  function handleChange(event) {
    const { name, value } = event.target;

    setForm((currentForm) => {
      const updatedForm = {
        ...currentForm,
        [name]: value,
      };

      console.log("Live Form Data:", updatedForm);

      return updatedForm;
    });
  }

  // POST: Add student / PUT: Update student
  async function handleSubmit(event) {
    event.preventDefault();

    setSaving(true);
    setError("");

    const student = {
      id: form.id ? Number(form.id) : null,
      name: form.name.trim(),
      course: form.course.trim(),
    };

    console.log("Submitting Student:", student);

    try {
      let response;

      if (editingId === null) {
        response = await axios.post(API_URL, student);
      } else {
        response = await axios.put(
          `${API_URL}/${editingId}`,
          student
        );
      }

      console.log("Server Response:", response.data);

      setForm(emptyForm);
      setEditingId(null);

      await fetchStudents();

      alert(
        response.data.message ||
        response.data.detail ||
        "Student saved successfully!"
      );
    } catch (requestError) {
      console.error("Submit Error:", requestError);
      setError(getErrorMessage(requestError));
    } finally {
      setSaving(false);
    }
  }

  // Edit student
  function startEditing(student) {
    setForm({
      id: String(student.id),
      name: student.name,
      course: student.course,
    });

    setEditingId(student.id);
    setError("");

    console.log("Editing Student:", student);
  }

  // Cancel editing
  function cancelEditing() {
    setForm(emptyForm);
    setEditingId(null);
    setError("");
  }

  // DELETE: Delete student
  async function deleteStudent(id) {
    const confirmDelete = window.confirm(
      "Are you sure you want to delete this student?"
    );

    if (!confirmDelete) {
      return;
    }

    setError("");

    try {
      const response = await axios.delete(
        `${API_URL}/${id}`
      );

      console.log("Deleted Student:", id);
      console.log("Server Response:", response.data);

      setStudents((currentStudents) =>
        currentStudents.filter(
          (student) => student.id !== id
        )
      );

      if (editingId === id) {
        cancelEditing();
      }
    } catch (requestError) {
      console.error("Delete Error:", requestError);
      setError(getErrorMessage(requestError));
    }
  }

  return (
    <main className="container">

      <h1>Student Management</h1>

      <p className="intro">
        Add, update, and manage student records.
      </p>

      {/* Student Form */}
      <form
        className="student-form"
        onSubmit={handleSubmit}
      >

        <input
          type="number"
          name="id"
          min="1"
          placeholder="ID (optional)"
          aria-label="Student ID"
          value={form.id}
          onChange={handleChange}
        />

        <input
          type="text"
          name="name"
          placeholder="Name"
          aria-label="Student name"
          value={form.name}
          onChange={handleChange}
          required
        />

        <input
          type="text"
          name="course"
          placeholder="Course"
          aria-label="Course"
          value={form.course}
          onChange={handleChange}
          required
        />

        <button
          type="submit"
          disabled={saving}
        >
          {saving
            ? "Saving..."
            : editingId === null
              ? "Add Student"
              : "Update Student"}
        </button>

        {editingId !== null && (
          <button
            type="button"
            className="cancel-btn"
            onClick={cancelEditing}
          >
            Cancel
          </button>
        )}

      </form>

      {/* Error Message */}
      {error && (
        <p className="error-message" role="alert">
          {error}
        </p>
      )}

      {/* Student Table */}
      <table>

        <thead>
          <tr>
            <th>ID</th>
            <th>Name</th>
            <th>Course</th>
            <th>Actions</th>
          </tr>
        </thead>

        <tbody>

          {loading ? (
            <tr>
              <td colSpan="4">
                Loading students...
              </td>
            </tr>
          ) : students.length === 0 ? (
            <tr>
              <td colSpan="4">
                No students found.
              </td>
            </tr>
          ) : (
            students.map((student) => (
              <tr key={student.id}>

                <td>{student.id}</td>
                <td>{student.name}</td>
                <td>{student.course}</td>

                <td>
                  <button
                    type="button"
                    className="edit-btn"
                    onClick={() => startEditing(student)}
                  >
                    Edit
                  </button>

                  {" "}

                  <button
                    type="button"
                    className="delete-btn"
                    onClick={() => deleteStudent(student.id)}
                  >
                    Delete
                  </button>
                </td>

              </tr>
            ))
          )}

        </tbody>

      </table>

    </main>
  );
}

export default App;