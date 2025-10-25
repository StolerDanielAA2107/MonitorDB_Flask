// Функция для преобразования данных в таблицу
function createTable(data) {
    let table = "<table class='table table-bordered'><thead><tr>";

    // Заголовки таблицы
    if (Array.isArray(data) && data.length > 0) {
        Object.keys(data[0]).forEach(function (key) {
            table += `<th>${key}</th>`;
        });
        table += "</tr></thead><tbody>";

        // Строки таблицы
        data.forEach(function (item, index) {
            table += "<tr>";
            Object.entries(item).forEach(function ([key, value]) {
                if (key === "query") {
                    // Ограниченный текст + кнопка для разворачивания
                    const id = `query-${index}`;
                    table += `<td>
                        <div class="query-preview" id="${id}">
                            <span class="short-text">${value.slice(0, 50)}...</span>
                            <span class="full-text d-none">${value}</span>
                            <button class="btn btn-link btn-sm toggle-query" data-id="${id}">Expand</button>
                        </div>
                    </td>`;
                } else if (key === "mean_exec_time" || key === "total_exec_time") {
                    // Округление до 2 знаков
                    table += `<td>${parseFloat(value).toFixed(2)}</td>`;
                } else {
                    table += `<td>${value}</td>`;
                }
            });
            table += "</tr>";
        });

        table += "</tbody></table>";
    } else if (typeof data === 'object') {
        table = "<table class='table table-bordered'><thead><tr>";
        Object.keys(data).forEach(function (key) {
            table += `<th>${key}</th>`;
        });
        table += "</tr><tbody><tr>";

        Object.entries(data).forEach(function ([key, value]) {
            if (key === "mean_exec_time" || key === "total_exec_time") {
                // Округление до 2 знаков
                table += `<td>${parseFloat(value).toFixed(2)}</td>`;
            } else {
                table += `<td>${value}</td>`;
            }
        });

        table += "</tr></tbody></table>";
    } else {
        table = "<p>Нет данных для отображения.</p>";
    }

    return table;
}

//Анонимная функция, которая используется как обработчик событий
$(document).ready(function () {
    // При нажатии на кнопку "Изменить"
    $('#editConnectionBtn').on('click', function () {
        console.log("1");
        $('#connectionInfo').hide();
        $('#editConnectionForm').show();
        $('#overlay').show();
    });

    // При нажатии на кнопку "Отмена"
    $('#cancelEditBtn').on('click', function () {
        console.log("2");
        $('#editConnectionForm').hide();
        $('#connectionInfo').show();
        $('#overlay').hide();
    });

    // Обработка формы для подключения
    $('#connectionForm').on('submit', function (event) {
        event.preventDefault();
        // Получаем новые данные из формы и отображаем их
        console.log("3");
        $('#dbHost').text($('#host').val());
        $('#dbPort').text($('#port').val());
        $('#dbName').text($('#databasename').val());
        $('#dbUser').text($('#user').val());

        // Закрываем форму и оверлей
        $('#editConnectionForm').hide();
        $('#connectionInfo').show();
        $('#overlay').hide();
    });
});

// Функция для выполнения запросов и отображения данных, т.н. Ajax-запрос для получения данных
function getApiData(url, elementId, expandedQueries) {
    $.get(url, function (data) {
        let content = createTable(data);
        $(elementId).html(content);

        // Восстановление развернутых запросов
        expandedQueries.forEach((id) => {
            $(`#${id} .short-text`).addClass('d-none');
            $(`#${id} .full-text`).removeClass('d-none');
            $(`#${id} .toggle-query`).text("Decrease"); // Восстановление текста кнопки
        });

        // Добавление обработчиков событий
        $('.toggle-query').off('click').on('click', function () {
            const id = $(this).data('id');
            const container = $(`#${id}`);
            const button = $(this);

            // Переключение видимости текста
            container.find('.short-text').toggleClass('d-none');
            container.find('.full-text').toggleClass('d-none');

            // Изменение текста кнопки
            if (button.text() === "Expand") {
                button.text("Decrease");
            } else {
                button.text("Expand");
            }

            // Обновление списка развернутых запросов
            if (expandedQueries.includes(id)) {
                expandedQueries.splice(expandedQueries.indexOf(id), 1);
            } else {
                expandedQueries.push(id);
            }
        });
    }).fail(function () {
        $(elementId).html("<span class='text-danger'>Ошибка запроса!</span>");
    });
}

// Список развернутых запросов
const expandedQueries = [];

// Инициализация первого обновления данных
refreshData();

// Обновление данных каждую секунду
setInterval(refreshData, 1000);

// Функция для обновления данных каждую секунду
function refreshData() {
    var dbName = document.getElementById("dbName").innerText
    var dbUser = document.getElementById("dbUser").innerText
    var dbHost = document.getElementById("dbHost").innerText
    var dbPort = document.getElementById("dbPort").innerText
    var password = document.getElementById("password").innerText


    if (dbName != "") {
        getApiData("/api/server-status", "#response", expandedQueries);
        getApiData("/api/get-connection-stats?user=" + dbUser + "&dbname=" + dbName + "&password=" + password + "&port=" + dbPort, "#connectionStats", expandedQueries);
        getApiData("/api/system-usage", "#systemUsage", expandedQueries);
        getApiData("/api/query-performance?user=" + dbUser + "&dbname=" + dbName + "&password=" + password + "&port=" + dbPort, "#queryPerformance", expandedQueries);
    }  
}

// Отчетность
function downloadReport() {
    window.location.href = "/api/download-report";
}

//Анонимная функция, которая вызывается каждый раз когда происходит событие (пользователь прокручивает страницы)
window.onscroll = function () {
    let scrollToTopBtn = document.getElementById('scrollToTopBtn');
    if (document.body.scrollTop > 200 || document.documentElement.scrollTop > 200) {
        scrollToTopBtn.style.display = "block";
    } else {
        scrollToTopBtn.style.display = "none";
    }
};

// Функция для прокрутки наверх
function scrollToTop() {
    document.body.scrollTop = 0;
    document.documentElement.scrollTop = 0;
}

//Обработчик события submit, привязанный к элементу формы supportForm.
document.getElementById('supportForm').addEventListener('submit', function (event) {
    event.preventDefault(); // Предотвращаем стандартное поведение формы

    // Получаем данные из формы
    const email = document.getElementById('supportEmail').value;
    const message = document.getElementById('supportMessage').value;

    // Проверка на наличие сообщения
    if (message.trim() === "") {
        alert('Пожалуйста, введите сообщение!');
        return;
    }

    // Отправляем данные на сервер
    fetch('/api/support', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({ email: email, message: message })
    })
        .then(response => response.json())
        .then(data => {
            if (data.message) {
                // Показать сообщение о подтверждении отправки
                document.getElementById('supportFormContainer').classList.add('d-none');
                document.getElementById('supportConfirmation').classList.remove('d-none');

                // Очистить форму
                document.getElementById('supportMessage').value = '';
            } else {
                alert('Ошибка при отправке сообщения');
            }
        })
        .catch(error => {
            console.error('Error:', error);
            alert('Ошибка при отправке сообщения');
        });
    setTimeout(function () {
        $('#supportModal').modal('hide'); // Закрыть модальное окно
    }, 3000); // Закроется через 3 секунды
});

//Анонимная функция, которая вызывается каждый раз когда происходит событие (пользователь меняет размер окна браузера) 
window.addEventListener('resize', function () {
    if (window.innerWidth < 768) {
        document.querySelector('.scroll-to-top').style.display = 'block';
    } else {
        document.querySelector('.scroll-to-top').style.display = 'none';
    }
});

document.querySelectorAll('.faq-item h3').forEach((question) => {
    question.addEventListener('click', () => {
        const answer = question.nextElementSibling;
        answer.style.display = answer.style.display === 'none' ? 'block' : 'none';
    });
});

document.getElementById('themeToggleBtn').addEventListener('click', function () {
    document.body.classList.toggle('dark-background');
});



