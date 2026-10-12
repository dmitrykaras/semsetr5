#include <glad/glad.h>
#include <GLFW/glfw3.h>
#include <iostream>
#include <string>
#include <cmath>

// ============================================================================
//  Лабораторная работа №2
//  "Работа с 3D изображением. Использование источников освещения"
//
//  Инициалы К, Д, А выводятся в виде объёмных букв (брусья с толщиной),
//  расставленных по кругу ("карусель"). Сцена освещается тремя цветными
//  точечными источниками света. У каждой буквы свой материал.
//  Вся композиция вращается вокруг произвольной оси; направление и скорость
//  вращения меняются с клавиатуры.
//
//  Управление:
//    1            - включить / выключить вращение
//    Up / Down    - увеличить / уменьшить скорость вращения
//    Left / Right - направление вращения (против / по часовой стрелки)
//    X, Y, Z      - включить / выключить составляющую оси вращения
//                   (например X+Y даёт диагональную ось)
//    4, 5, 6      - включить / выключить источник света №1 / №2 / №3
//    0            - сбросить положение композиции
//    Esc          - выход
// ============================================================================

const float PI = 3.14159265358979f;

//  Состояние программы (меняется из key_callback)
bool  isRotating = true; // вращение включено
float rotSpeed = 45.0f; // скорость, градусов в секунду
float rotDir = 1.0f; // +1 / -1 - направление вращения
bool  axisX = false; // составляющие оси вращения
bool  axisY = true;
bool  axisZ = false;
bool  lightOn[3] = { true, true, true };
bool  resetRequested = false;

const float SPEED_STEP = 10.0f;
const float SPEED_MAX = 360.0f;

void key_callback(GLFWwindow* window, int key, int scancode, int action, int mods)
{
    if (action == GLFW_RELEASE) return;

    // Эти клавиши срабатывают при удержании (GLFW_REPEAT)
    if (key == GLFW_KEY_UP)   rotSpeed = std::fmin(rotSpeed + SPEED_STEP, SPEED_MAX);
    if (key == GLFW_KEY_DOWN) rotSpeed = std::fmax(rotSpeed - SPEED_STEP, 0.0f);

    // Остальные только по первому нажатию
    if (action != GLFW_PRESS) return;

    if (key == GLFW_KEY_ESCAPE) glfwSetWindowShouldClose(window, GLFW_TRUE);
    if (key == GLFW_KEY_1)      isRotating = !isRotating;
    if (key == GLFW_KEY_LEFT)   rotDir = 1.0f;
    if (key == GLFW_KEY_RIGHT)  rotDir = -1.0f;

    if (key == GLFW_KEY_X) axisX = !axisX;
    if (key == GLFW_KEY_Y) axisY = !axisY;
    if (key == GLFW_KEY_Z) axisZ = !axisZ;
    // Ось не может быть нулевой - в этом случае возвращаем вертикальную
    if (!axisX && !axisY && !axisZ) axisY = true;

    if (key == GLFW_KEY_4) lightOn[0] = !lightOn[0];
    if (key == GLFW_KEY_5) lightOn[1] = !lightOn[1];
    if (key == GLFW_KEY_6) lightOn[2] = !lightOn[2];

    if (key == GLFW_KEY_0) resetRequested = true;
}


//  Геометрия: объёмные буквы из брусьев

// Размеры буквы (локальная система координат, центр буквы в (0,0,0))
const float LW = 2.0f; // ширина
const float LH = 3.0f; // высота
const float LT = 0.45f; // толщина штриха (в плоскости буквы)
const float LD = 0.60f; // глубина (выдавливание вдоль оси Z)

// Одна плоская грань, разбитая сеткой nu x nv квадратиков.
// Разбиение нужно, потому что в фиксированном конвейере освещение считается
// в вершинах: на одном большом квадрате блик был бы "размазан" или потерян.
// p - начальный угол, u и v - рёбра грани, n - нормаль.
void drawFace(const float p[3], const float u[3], const float v[3],
    const float n[3], int nu, int nv)
{
    glNormal3fv(n);
    glBegin(GL_QUADS);
    for (int i = 0; i < nu; ++i) {
        for (int j = 0; j < nv; ++j) {
            float a = (float)i / nu, b = (float)(i + 1) / nu;
            float c = (float)j / nv, d = (float)(j + 1) / nv;
            glVertex3f(p[0] + u[0] * a + v[0] * c, p[1] + u[1] * a + v[1] * c, p[2] + u[2] * a + v[2] * c);
            glVertex3f(p[0] + u[0] * b + v[0] * c, p[1] + u[1] * b + v[1] * c, p[2] + u[2] * b + v[2] * c);
            glVertex3f(p[0] + u[0] * b + v[0] * d, p[1] + u[1] * b + v[1] * d, p[2] + u[2] * b + v[2] * d);
            glVertex3f(p[0] + u[0] * a + v[0] * d, p[1] + u[1] * a + v[1] * d, p[2] + u[2] * a + v[2] * d);
        }
    }
    glEnd();
}

// Число сегментов сетки для отрезка длиной len (примерно по 0.2 на сегмент)
int segs(float len)
{
    int s = (int)std::ceil(len / 0.2f);
    return s < 1 ? 1 : s;
}

// Объёмный брус: отрезок (x1,y1)-(x2,y2) шириной t, выдавленный по Z на глубину d.
// Это аналог drawLine() но уже с толщиной и глубиной.
void drawBar(float x1, float y1, float x2, float y2, float t = LT, float d = LD)
{
    float dx = x2 - x1, dy = y2 - y1;
    float len = std::sqrt(dx * dx + dy * dy);
    dx /= len; dy /= len; // единичное направление отрезка
    float nx = -dy, ny = dx; // единичная нормаль к отрезку (в плоскости XY)
    float h = t * 0.5f, z0 = -d * 0.5f;

    // Четыре угла основания (в плоскости XY)
    float ax = x1 + nx * h, ay = y1 + ny * h; // начало, "левая" сторона
    float bx = x1 - nx * h, by = y1 - ny * h; // начало, "правая" сторона
    float ex = x2 + nx * h, ey = y2 + ny * h; // конец,  "левая" сторона

    int nL = segs(len), nT = segs(t), nD = segs(d);

    // Передняя (+Z) и задняя (-Z) грани
    {
        float p[3] = { bx, by,  d * 0.5f };
        float u[3] = { dx * len, dy * len, 0 };
        float v[3] = { nx * t,   ny * t,   0 };
        float n[3] = { 0, 0, 1 };
        drawFace(p, u, v, n, nL, nT);
    }
    {
        float p[3] = { bx, by, z0 };
        float u[3] = { dx * len, dy * len, 0 };
        float v[3] = { nx * t,   ny * t,   0 };
        float n[3] = { 0, 0, -1 };
        drawFace(p, u, v, n, nL, nT);
    }
    // Боковая грань со стороны +нормали
    {
        float p[3] = { ax, ay, z0 };
        float u[3] = { dx * len, dy * len, 0 };
        float v[3] = { 0, 0, d };
        float n[3] = { nx, ny, 0 };
        drawFace(p, u, v, n, nL, nD);
    }
    // Боковая грань со стороны -нормали
    {
        float p[3] = { bx, by, z0 };
        float u[3] = { dx * len, dy * len, 0 };
        float v[3] = { 0, 0, d };
        float n[3] = { -nx, -ny, 0 };
        drawFace(p, u, v, n, nL, nD);
    }
    // Торец в начале отрезка
    {
        float p[3] = { bx, by, z0 };
        float u[3] = { nx * t, ny * t, 0 };
        float v[3] = { 0, 0, d };
        float n[3] = { -dx, -dy, 0 };
        drawFace(p, u, v, n, nT, nD);
    }
    // Торец в конце отрезка
    {
        float p[3] = { x2 - nx * h, y2 - ny * h, z0 };
        float u[3] = { nx * t, ny * t, 0 };
        float v[3] = { 0, 0, d };
        float n[3] = { dx, dy, 0 };
        drawFace(p, u, v, n, nT, nD);
    }
    (void)ex; (void)ey;
}

// Буква К
void drawK()
{
    float x0 = -LW / 2 + LT / 2; // ось вертикального штриха (с отступом на половину толщины)
    float x1 = LW / 2 - LT * 0.35f; // правый край диагоналей
    float yT = LH / 2 - LT * 0.35f;
    float yB = -LH / 2 + LT * 0.35f;
    float yM = 0.0f;

    drawBar(x0, -LH / 2, x0, LH / 2); // вертикаль
    drawBar(x0, yM, x1, yT); // верхняя диагональ
    drawBar(x0, yM, x1, yB); // нижняя диагональ
}

//  Буква Д
void drawD()
{
    float m = LT / 2; // отступ осей штрихов от границы
    float legH = LH * 0.15f;
    float topW = LW * 0.7f;
    float topMargin = (LW - topW) * 0.5f;
    float xl = -LW / 2 + m, xr = LW / 2 - m; // левая / правая ось
    float yTop = LH / 2 - m;
    float yBody = -LH / 2 + legH + m;
    float yBot = -LH / 2;

    drawBar(-LW / 2 + topMargin, yTop, LW / 2 - topMargin, yTop); // верхняя перекладина
    drawBar(-LW / 2 + topMargin, yTop, xl, yBody); // левая наклонная
    drawBar(LW / 2 - topMargin, yTop, xr, yBody); // правая наклонная
    drawBar(xl - m, yBody, xr + m, yBody); // нижняя перекладина тела
    drawBar(xl, yBody, xl, yBot); // левая ножка
    drawBar(xr, yBody, xr, yBot); // правая ножка
}

//  Буква А
void drawA()
{
    float m = LT * 0.5f;
    float xl = -LW / 2 + m, xr = LW / 2 - m;
    float yB = -LH / 2;
    float yApex = LH / 2 - LT * 0.35f;
    float crossY = yB + LH * 0.4f;
    // Перекладина идёт от левой диагонали до правой (на высоте crossY)
    float k = (crossY - yB) / (yApex - yB); // доля пути вдоль диагонали
    float cl = xl + (0.0f - xl) * k;
    float cr = xr + (0.0f - xr) * k;

    drawBar(xl, yB, 0.0f, yApex); // левая диагональ
    drawBar(xr, yB, 0.0f, yApex); // правая диагональ
    drawBar(cl, crossY, cr, crossY); // перекладина
}


//  Материалы
struct Material {
    float ambient[4];
    float diffuse[4];
    float specular[4];
    float emission[4];
    float shininess; // 0..128: чем больше, тем меньше и ярче блик
};

void applyMaterial(const Material& m)
{
    glMaterialfv(GL_FRONT_AND_BACK, GL_AMBIENT, m.ambient);
    glMaterialfv(GL_FRONT_AND_BACK, GL_DIFFUSE, m.diffuse);
    glMaterialfv(GL_FRONT_AND_BACK, GL_SPECULAR, m.specular);
    glMaterialfv(GL_FRONT_AND_BACK, GL_EMISSION, m.emission);
    glMaterialf(GL_FRONT_AND_BACK, GL_SHININESS, m.shininess);
}

// К - отражающий материал (полированный хром)
const Material MAT_K = {
    { 0.22f, 0.22f, 0.24f, 1.0f },   // ambient
    { 0.40f, 0.40f, 0.43f, 1.0f },   // diffuse
    { 1.00f, 1.00f, 1.00f, 1.0f },   // specular
    { 0.00f, 0.00f, 0.00f, 1.0f },   // emission
    45.0f
};

// Д - матовый материал (краска, штукатурка)
const Material MAT_D = {
    { 0.20f, 0.20f, 0.20f, 1.0f },
    { 0.80f, 0.80f, 0.80f, 1.0f },
    { 0.00f, 0.00f, 0.00f, 1.0f },
    { 0.00f, 0.00f, 0.00f, 1.0f },
    0.0f
};

// А - поглащающий материал (чёрная резина, бархат)
const Material MAT_A = {
    { 0.05f, 0.05f, 0.06f, 1.0f },
    { 0.18f, 0.18f, 0.21f, 1.0f },
    { 0.08f, 0.08f, 0.08f, 1.0f },
    { 0.00f, 0.00f, 0.00f, 1.0f },
    8.0f
};


// Источники света
struct LightDef {
    float angleDeg; // позиция на окружности вокруг композиции
    float radius;
    float height;
    float color[3];
};

// Три цветных точечных источника
const LightDef LIGHTS[3] = {
    { -75.0f, 4.6f, -1.9f, { 1.0f, 0.15f, 0.15f } }, // красный
    {   0.0f, 4.6f, -1.9f, { 0.15f, 1.0f, 0.15f } }, // зелёный
    {  75.0f, 4.6f, -1.9f, { 0.25f, 0.35f, 1.0f } }, // синий
};

void lightPosition(int i, float out[3])
{
    float a = LIGHTS[i].angleDeg * PI / 180.0f;
    out[0] = LIGHTS[i].radius * std::sin(a);
    out[1] = LIGHTS[i].height;
    out[2] = LIGHTS[i].radius * std::cos(a);
}

// Положения/параметры источников нужно задавать после установки камеры и до поворота композиции
void setupLights()
{
    for (int i = 0; i < 3; ++i) {
        GLenum L = GL_LIGHT0 + i;
        if (!lightOn[i]) { glDisable(L); continue; }
        glEnable(L);

        float pos[4];
        lightPosition(i, pos);
        pos[3] = 1.0f; // w=1 - точечный источник
        float amb[4] = { 0.0f, 0.0f, 0.0f, 1.0f };
        const float I = 1.6f; // общая яркость источников
        float dif[4] = { LIGHTS[i].color[0] * I, LIGHTS[i].color[1] * I, LIGHTS[i].color[2] * I, 1.0f };
        float spc[4] = { LIGHTS[i].color[0], LIGHTS[i].color[1], LIGHTS[i].color[2], 1.0f };

        glLightfv(L, GL_POSITION, pos);
        glLightfv(L, GL_AMBIENT, amb);
        glLightfv(L, GL_DIFFUSE, dif);
        glLightfv(L, GL_SPECULAR, spc);
        // Затухание 1 / (kc + kl*d + kq*d^2): ближний источник светит заметно сильнее
        glLightf(L, GL_CONSTANT_ATTENUATION, 0.6f);
        glLightf(L, GL_LINEAR_ATTENUATION, 0.0f);
        glLightf(L, GL_QUADRATIC_ATTENUATION, 0.06f);
    }
}

// Маленький куб-маркер на месте источника (чтобы было видно, где он стоит)
void drawLightMarkers()
{
    glDisable(GL_LIGHTING);
    for (int i = 0; i < 3; ++i) {
        float p[3];
        lightPosition(i, p);
        if (lightOn[i]) glColor3f(LIGHTS[i].color[0], LIGHTS[i].color[1], LIGHTS[i].color[2]);
        else            glColor3f(0.25f, 0.25f, 0.25f);
        glPushMatrix();
        glTranslatef(p[0], p[1], p[2]);
        glScalef(0.2f, 0.2f, 0.2f);
        glBegin(GL_QUADS);
        glVertex3f(-1, -1, 1); glVertex3f(1, -1, 1); glVertex3f(1, 1, 1); glVertex3f(-1, 1, 1);
        glVertex3f(-1, -1, -1); glVertex3f(-1, 1, -1); glVertex3f(1, 1, -1); glVertex3f(1, -1, -1);
        glVertex3f(-1, 1, -1); glVertex3f(-1, 1, 1); glVertex3f(1, 1, 1); glVertex3f(1, 1, -1);
        glVertex3f(-1, -1, -1); glVertex3f(1, -1, -1); glVertex3f(1, -1, 1); glVertex3f(-1, -1, 1);
        glVertex3f(1, -1, -1); glVertex3f(1, 1, -1); glVertex3f(1, 1, 1); glVertex3f(1, -1, 1);
        glVertex3f(-1, -1, -1); glVertex3f(-1, -1, 1); glVertex3f(-1, 1, 1); glVertex3f(-1, 1, -1);
        glEnd();
        glPopMatrix();
    }
    glEnable(GL_LIGHTING);
}


//  Накопленная матрица ориентации композиции
float orient[16] = { 1,0,0,0,  0,1,0,0,  0,0,1,0,  0,0,0,1 };

void resetOrientation()
{
    for (int i = 0; i < 16; ++i) orient[i] = (i % 5 == 0) ? 1.0f : 0.0f;
}

// Борьба с накоплением ошибок округления: делаем столбцы 3x3 ортонормированными
void orthonormalize()
{
    float* c0 = &orient[0]; float* c1 = &orient[4]; float* c2 = &orient[8];
    auto norm = [](float* v) {
        float l = std::sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]);
        v[0] /= l; v[1] /= l; v[2] /= l;
        };
    norm(c0);
    float d = c1[0] * c0[0] + c1[1] * c0[1] + c1[2] * c0[2];
    for (int i = 0; i < 3; ++i) c1[i] -= d * c0[i];
    norm(c1);
    c2[0] = c0[1] * c1[2] - c0[2] * c1[1];      // c2 = c0 x c1
    c2[1] = c0[2] * c1[0] - c0[0] * c1[2];
    c2[2] = c0[0] * c1[1] - c0[1] * c1[0];
}

void rotateOrientation(float angleDeg)
{
    glMatrixMode(GL_MODELVIEW);
    glPushMatrix();
    glLoadIdentity();
    // Ось - сумма включённых координатных осей (glRotatef сам её нормирует)
    glRotatef(angleDeg, axisX ? 1.0f : 0.0f, axisY ? 1.0f : 0.0f, axisZ ? 1.0f : 0.0f);
    glMultMatrixf(orient);                      // новый поворот * прежняя ориентация
    glGetFloatv(GL_MODELVIEW_MATRIX, orient);
    glPopMatrix();
    orthonormalize();
}


//  main
int main()
{
    if (!glfwInit()) return -1;

    GLFWwindow* window = glfwCreateWindow(1000, 700, "Lab 2", NULL, NULL);
    if (window == NULL) {
        glfwTerminate();
        return -1;
    }
    glfwMakeContextCurrent(window);
    glfwSwapInterval(1); // вертикальная синхронизация

    if (!gladLoadGLLoader((GLADloadproc)glfwGetProcAddress)) return -1;

    glfwSetKeyCallback(window, key_callback);

    //  Одноразовая настройка состояния OpenGL 
    glEnable(GL_DEPTH_TEST); // объёмное изображение -> нужен буфер глубины
    glEnable(GL_LIGHTING); // включаем расчёт освещения
    glEnable(GL_NORMALIZE); // нормали остаются единичными при любых преобразованиях
    glShadeModel(GL_SMOOTH);
    glLightModeli(GL_LIGHT_MODEL_LOCAL_VIEWER, GL_TRUE); // более точные блики
    float globalAmbient[4] = { 0.14f, 0.14f, 0.17f, 1.0f };
    glLightModelfv(GL_LIGHT_MODEL_AMBIENT, globalAmbient);

    // Радиус "карусели" и углы, на которых стоят буквы
    const float ringR = 3.0f;
    const float letterBaseAngle[3] = { 0.0f, -120.0f, 120.0f };   // К, Д, А

    double lastTime = glfwGetTime();
    double titleTimer = 0.0;

    while (!glfwWindowShouldClose(window))
    {
        double now = glfwGetTime();
        float dt = (float)(now - lastTime);
        lastTime = now;

        if (resetRequested) { resetOrientation(); resetRequested = false; }
        if (isRotating) rotateOrientation(rotDir * rotSpeed * dt);

        // Информация о состоянии в заголовке окна (обновляем 4 раза в секунду)
        titleTimer += dt;
        if (titleTimer > 0.25) {
            titleTimer = 0.0;
            std::string t = "Lab 2 | rotation: ";
            t += isRotating ? "ON" : "OFF";
            t += " | speed: " + std::to_string((int)rotSpeed) + " deg/s";
            t += rotDir > 0 ? " | dir: CCW" : " | dir: CW";
            t += " | axis: ";
            if (axisX) t += "X";
            if (axisY) t += "Y";
            if (axisZ) t += "Z";
            t += " | lights: ";
            for (int i = 0; i < 3; ++i) t += lightOn[i] ? "1" : "-";
            glfwSetWindowTitle(window, t.c_str());
        }

        // Отрисовка 
        int fbw, fbh;
        glfwGetFramebufferSize(window, &fbw, &fbh);
        if (fbh == 0) fbh = 1;
        glViewport(0, 0, fbw, fbh);

        glClearColor(0.10f, 0.11f, 0.15f, 1.0f);
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);

        // Перспективная проекция
        glMatrixMode(GL_PROJECTION);
        glLoadIdentity();
        double nearZ = 1.0, farZ = 100.0;
        double top = nearZ * std::tan(45.0 * 0.5 * PI / 180.0);
        double right = top * (double)fbw / (double)fbh;
        glFrustum(-right, right, -top, top, nearZ, farZ);

        // Камера: отодвигаем сцену и слегка наклоняем, чтобы смотреть чуть сверху
        glMatrixMode(GL_MODELVIEW);
        glLoadIdentity();
        glTranslatef(0.0f, -0.4f, -12.5f);
        glRotatef(12.0f, 1.0f, 0.0f, 0.0f);

        // Источники света неподвижны относительно мира
        setupLights();
        drawLightMarkers();

        // Поворот всей композиции
        glMultMatrixf(orient);

        // Три буквы на окружности
        const Material* mats[3] = { &MAT_K, &MAT_D, &MAT_A };
        for (int i = 0; i < 3; ++i) {
            glPushMatrix();
            glRotatef(letterBaseAngle[i], 0.0f, 1.0f, 0.0f);
            glTranslatef(0.0f, 0.0f, ringR);
            applyMaterial(*mats[i]);
            if (i == 0) drawK();
            if (i == 1) drawD();
            if (i == 2) drawA();
            glPopMatrix();
        }

        glfwSwapBuffers(window);
        glfwPollEvents();
    }

    glfwTerminate();
    return 0;
}