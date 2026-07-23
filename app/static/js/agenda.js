const feedback = document.querySelector("#feedback");
const searchInput = document.querySelector("#search");
const searchButton = document.querySelector("#search-button");
const clearButton = document.querySelector("#clear-button");

const table = new Tabulator("#appointments-table", {
  layout: "fitColumns",
  placeholder: "Nenhum agendamento disponível.",
  height: "420px",
  responsiveLayout: "collapse",
  columns: [
    { title: "Data", field: "data", sorter: "date", width: 120 },
    { title: "Horário", field: "horario", width: 100 },
    { title: "Paciente", field: "paciente", minWidth: 190 },
    { title: "CPF", field: "cpf", minWidth: 150 },
    { title: "Médico", field: "medico", minWidth: 190 },
    { title: "Especialidade", field: "especialidade", minWidth: 150 },
    { title: "Convênio", field: "convenio", minWidth: 145 },
    { title: "Status", field: "status", width: 125 },
  ],
});

function setFeedback(message, isError = false) {
  feedback.textContent = message;
  feedback.style.color = isError ? "#b42318" : "#667085";
}

async function loadAppointments() {
  const query = searchInput.value.trim();
  setFeedback("Carregando agenda...");

  try {
    const response = await fetch(`/api/appointments?q=${encodeURIComponent(query)}`);
    const payload = await response.json();

    if (!response.ok) {
      table.setData([]);
      setFeedback(payload.error || "Não foi possível carregar a agenda.", true);
      return;
    }

    table.setData(payload.appointments || []);
    if (payload.message) {
      setFeedback(payload.message);
      return;
    }

    const total = payload.appointments.length;
    setFeedback(total === 1 ? "1 agendamento encontrado." : `${total} agendamentos encontrados.`);
  } catch (error) {
    table.setData([]);
    setFeedback("A agenda está temporariamente indisponível.", true);
  }
}

searchButton.addEventListener("click", loadAppointments);
clearButton.addEventListener("click", () => {
  searchInput.value = "";
  loadAppointments();
});
searchInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter") {
    event.preventDefault();
    loadAppointments();
  }
});

loadAppointments();

