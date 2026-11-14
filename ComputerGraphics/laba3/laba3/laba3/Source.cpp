#include <glad/glad.h>
#include <GLFW/glfw3.h>

#include <algorithm>
#include <cmath>
#include <string>
#include <vector>

const float PI = 3.14159265358979f;

//  Состояние программы (меняется из key_callback)
bool  isRotating = true;   // вращение включено
float rotSpeed = 30.0f;   // скорость вращения, градусов в секунду
float rotDir = 1.0f;     // +1 / -1 - направление вращения
bool  axisX = false;      // составляющие оси вращения
bool  axisY = true;
bool  axisZ = false;
bool  texturesOn = true;   // наложение текстур
bool  fogOn = true;      // туман
bool  mirrorOn = true;   // отражение в полу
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

    if (key == GLFW_KEY_T) texturesOn = !texturesOn;
    if (key == GLFW_KEY_F) fogOn = !fogOn;
    if (key == GLFW_KEY_R) mirrorOn = !mirrorOn;

    if (key == GLFW_KEY_0) resetRequested = true;
}


//  Процедурные текстуры
// Три разные текстуры генерируются в памяти, внешние файлы проекту не нужны.

const int TEX_SIZE = 256;

struct Texture {
    GLuint id;    // имя текстуры в OpenGL
    float  scale; // число повторов текстуры на единицу длины
};

Texture g_tex[3];        // К, Д, А
float   g_texScale = 0.4f; // масштаб наложения текстуры (для каждой буквы свой)

unsigned char byteClamp(float v)
{
    if (v < 0.0f)   return 0;
    if (v > 255.0f) return 255;
    return (unsigned char)v;
}

// Кирпичная кладка: ряды кирпича со смещением через ряд и светлым швом
std::vector<unsigned char> makeBrick()
{
    std::vector<unsigned char> px(TEX_SIZE * TEX_SIZE * 3);
    const int rows = 8, cols = 4, mortar = 3;
    const int rowH = TEX_SIZE / rows, colW = TEX_SIZE / cols;

    for (int y = 0; y < TEX_SIZE; ++y) {
        for (int x = 0; x < TEX_SIZE; ++x) {
            int row = y / rowH;
            int offset = (row % 2) ? colW / 2 : 0;    // смещение рядов
            int bx = (x + offset) % colW;             // координата внутри кирпича
            int by = y % rowH;
            bool isMortar = (bx < mortar) || (by < mortar);

            // Небольшая неравномерность окраски, чтобы кладка не была плоской
            float n = 12.0f * std::sin(x * 0.31f) * std::cos(y * 0.23f);
            float r, g, b;
            if (isMortar) {
                r = 196.0f; g = 188.0f; b = 172.0f;
            } else {
                r = 158.0f + n; g = 74.0f + n * 0.4f; b = 60.0f + n * 0.3f;
            }
            int i = (y * TEX_SIZE + x) * 3;
            px[i + 0] = byteClamp(r);
            px[i + 1] = byteClamp(g);
            px[i + 2] = byteClamp(b);
        }
    }
    return px;
}

// Шахматная плитка: клетки двух близких оттенков с тонкой расшивкой
std::vector<unsigned char> makeChecker()
{
    std::vector<unsigned char> px(TEX_SIZE * TEX_SIZE * 3);
    const int cells = 8, cell = TEX_SIZE / cells;

    for (int y = 0; y < TEX_SIZE; ++y) {
        for (int x = 0; x < TEX_SIZE; ++x) {
            bool dark = ((x / cell) + (y / cell)) % 2 == 0;
            bool seam = ((x % cell) < 2) || ((y % cell) < 2);
            float r, g, b;
            if (seam) {
                r = 30.0f; g = 38.0f; b = 46.0f;
            } else if (dark) {
                r = 38.0f; g = 96.0f; b = 132.0f;
            } else {
                r = 178.0f; g = 208.0f; b = 216.0f;
            }
            int i = (y * TEX_SIZE + x) * 3;
            px[i + 0] = byteClamp(r);
            px[i + 1] = byteClamp(g);
            px[i + 2] = byteClamp(b);
        }
    }
    return px;
}

// Мрамор: тёмно-зелёная основа и светлые прожилки
std::vector<unsigned char> makeMarble()
{
    std::vector<unsigned char> px(TEX_SIZE * TEX_SIZE * 3);

    for (int y = 0; y < TEX_SIZE; ++y) {
        for (int x = 0; x < TEX_SIZE; ++x) {
            float u = (float)x / TEX_SIZE, v = (float)y / TEX_SIZE;
            // Сумма синусов с разными периодами даёт извилистые прожилки
            float s1 = std::sin(6.283f * 3.0f * v);
            float w = std::sin(6.283f * (2.0f * u + 1.0f * v) + 1.7f * s1)
                + 0.6f * std::sin(6.283f * (5.0f * u - 2.0f * v));
            float vein = 1.0f - std::fmin(std::fabs(w) / 0.40f, 1.0f);
            vein = std::pow(vein, 0.8f);

            int i = (y * TEX_SIZE + x) * 3;
            px[i + 0] = byteClamp(38.0f + 200.0f * vein);
            px[i + 1] = byteClamp(74.0f + 176.0f * vein);
            px[i + 2] = byteClamp(56.0f + 186.0f * vein);
        }
    }
    return px;
}

void uploadTexture(GLuint id, const std::vector<unsigned char>& px)
{
    glBindTexture(GL_TEXTURE_2D, id);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGB8, TEX_SIZE, TEX_SIZE, 0,
        GL_RGB, GL_UNSIGNED_BYTE, px.data());
    glGenerateMipmap(GL_TEXTURE_2D); // без мип-уровней мелкий рисунок "рябит"
}

void setupTextures()
{
    std::vector<unsigned char> data[3] = {
        makeBrick(), makeChecker(), makeMarble()
    };
    // Масштаб подобран так, чтобы рисунок на буквах был соразмерен штриху
    const float scale[3] = { 0.45f, 0.30f, 0.38f };

    GLuint ids[3];
    glGenTextures(3, ids);
    for (int i = 0; i < 3; ++i) {
        uploadTexture(ids[i], data[i]);
        g_tex[i].id = ids[i];
        g_tex[i].scale = scale[i];
    }
}


//  Геометрия: объёмные буквы из брусьев

// Размеры буквы (локальная система координат, центр буквы в (0,0,0))
const float LW = 2.0f;  // ширина
const float LH = 3.0f;  // высота
const float LT = 0.45f; // толщина штриха (в плоскости буквы)
const float LD = 0.60f; // глубина (выдавливание вдоль оси Z)

// Одна плоская грань, разбитая сеткой nu x nv квадратиков.
// Разбиение нужно, чтобы освещение (считается в вершинах) и туман
// выглядели плавно, а не "клочьями".
// p - начальный угол, u и v - рёбра грани, n - нормаль.
// planar == true  - текстурные координаты берутся из объектных X,Y:
//                   рисунок непрерывно переходит с бруса на брус, без швов.
// planar == false - координаты вдоль рёбер грани (боковины и торцы).
void drawFace(const float p[3], const float u[3], const float v[3],
    const float n[3], int nu, int nv, bool planar)
{
    float lu = std::sqrt(u[0] * u[0] + u[1] * u[1] + u[2] * u[2]);
    float lv = std::sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]);

    glNormal3fv(n);
    glBegin(GL_QUADS);
    for (int i = 0; i < nu; ++i) {
        for (int j = 0; j < nv; ++j) {
            float a = (float)i / nu, b = (float)(i + 1) / nu;
            float c = (float)j / nv, d = (float)(j + 1) / nv;
            // Обход угла против часовой стрелки
            const float sa[4] = { a, b, b, a };
            const float sc[4] = { c, c, d, d };
            for (int k = 0; k < 4; ++k) {
                float x = p[0] + u[0] * sa[k] + v[0] * sc[k];
                float y = p[1] + u[1] * sa[k] + v[1] * sc[k];
                float z = p[2] + u[2] * sa[k] + v[2] * sc[k];
                float uu = sa[k] * lu * g_texScale;
                float vv = sc[k] * lv * g_texScale;
                if (planar) glTexCoord2f(x * g_texScale, y * g_texScale);
                else        glTexCoord2f(uu, vv);
                glVertex3f(x, y, z);
            }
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

// Объёмный брус: отрезок (x1,y1)-(x2,y2) шириной t, выдавленный по Z на глубину d
void drawBar(float x1, float y1, float x2, float y2, float t = LT, float d = LD)
{
    float dx = x2 - x1, dy = y2 - y1;
    float len = std::sqrt(dx * dx + dy * dy);
    dx /= len; dy /= len;     // единичное направление отрезка
    float nx = -dy, ny = dx;  // единичная нормаль к отрезку (в плоскости XY)
    float h = t * 0.5f, z0 = -d * 0.5f;

    // Четыре угла основания (в плоскости XY)
    float ax = x1 + nx * h, ay = y1 + ny * h; // начало, "левая" сторона
    float bx = x1 - nx * h, by = y1 - ny * h; // начало, "правая" сторона

    int nL = segs(len), nT = segs(t), nD = segs(d);

    // Передняя (+Z) и задняя (-Z) грани: рисунок по объектным X,Y
    {
        float p[3] = { bx, by,  d * 0.5f };
        float u[3] = { dx * len, dy * len, 0 };
        float v[3] = { nx * t,   ny * t,   0 };
        float n[3] = { 0, 0, 1 };
        drawFace(p, u, v, n, nL, nT, true);
    }
    {
        float p[3] = { bx, by, z0 };
        float u[3] = { dx * len, dy * len, 0 };
        float v[3] = { nx * t,   ny * t,   0 };
        float n[3] = { 0, 0, -1 };
        drawFace(p, u, v, n, nL, nT, true);
    }
    // Боковая грань со стороны +нормали
    {
        float p[3] = { ax, ay, z0 };
        float u[3] = { dx * len, dy * len, 0 };
        float v[3] = { 0, 0, d };
        float n[3] = { nx, ny, 0 };
        drawFace(p, u, v, n, nL, nD, false);
    }
    // Боковая грань со стороны -нормали
    {
        float p[3] = { bx, by, z0 };
        float u[3] = { dx * len, dy * len, 0 };
        float v[3] = { 0, 0, d };
        float n[3] = { -nx, -ny, 0 };
        drawFace(p, u, v, n, nL, nD, false);
    }
    // Торец в начале отрезка
    {
        float p[3] = { bx, by, z0 };
        float u[3] = { nx * t, ny * t, 0 };
        float v[3] = { 0, 0, d };
        float n[3] = { -dx, -dy, 0 };
        drawFace(p, u, v, n, nT, nD, false);
    }
    // Торец в конце отрезка
    {
        float p[3] = { x2 - nx * h, y2 - ny * h, z0 };
        float u[3] = { nx * t, ny * t, 0 };
        float v[3] = { 0, 0, d };
        float n[3] = { dx, dy, 0 };
        drawFace(p, u, v, n, nT, nD, false);
    }
}

// Буква К
void drawK()
{
    float x0 = -LW / 2 + LT / 2; // ось вертикального штриха
    float x1 = LW / 2 - LT * 0.35f; // правый край диагоналей
    float yT = LH / 2 - LT * 0.35f;
    float yB = -LH / 2 + LT * 0.35f;

    drawBar(x0, -LH / 2, x0, LH / 2); // вертикаль
    drawBar(x0, 0.0f, x1, yT);       // верхняя диагональ
    drawBar(x0, 0.0f, x1, yB);       // нижняя диагональ
}

// Буква Д
void drawD()
{
    float m = LT / 2; // отступ осей штрихов от границы
    float legH = LH * 0.22f; // высота ножек
    float topW = LW * 0.62f; // ширина верхней части
    float xl = -LW / 2 + m, xr = LW / 2 - m; // левая / правая ось
    float yTop = LH / 2 - m;
    float yBody = -LH / 2 + legH + m;
    float yBot = -LH / 2;

    drawBar(-topW / 2, yTop, topW / 2, yTop);      // верхняя перекладина
    drawBar(-topW / 2, yTop, xl, yBody);           // левая наклонная
    drawBar(topW / 2, yTop, xr, yBody);            // правая наклонная
    drawBar(xl - m * 0.6f, yBody, xr + m * 0.6f, yBody); // нижняя перекладина тела
    drawBar(xl, yBody, xl, yBot);                  // левая ножка
    drawBar(xr, yBody, xr, yBot);                  // правая ножка
}

// Буква А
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

// Материал текстурированных букв: цвет берётся из текстуры (белый diffuse),
// specular оставляет блики от источников света.
const Material MAT_TEX = {
    { 0.35f, 0.35f, 0.35f, 1.0f },
    { 1.00f, 1.00f, 1.00f, 1.0f },
    { 0.45f, 0.45f, 0.45f, 1.0f },
    { 0.00f, 0.00f, 0.00f, 1.0f },
    24.0f
};

// Материалы букв при отключённых текстурах (клавиша T)
const Material MAT_PLAIN[3] = {
    // К - красная, Д - голубая, А - зелёная
    { { 0.22f, 0.06f, 0.05f, 1.0f }, { 0.82f, 0.24f, 0.18f, 1.0f },
      { 0.50f, 0.40f, 0.40f, 1.0f }, { 0.00f, 0.00f, 0.00f, 1.0f }, 24.0f },
    { { 0.05f, 0.16f, 0.22f, 1.0f }, { 0.20f, 0.62f, 0.80f, 1.0f },
      { 0.50f, 0.50f, 0.55f, 1.0f }, { 0.00f, 0.00f, 0.00f, 1.0f }, 24.0f },
    { { 0.06f, 0.18f, 0.10f, 1.0f }, { 0.30f, 0.78f, 0.40f, 1.0f },
      { 0.50f, 0.50f, 0.55f, 1.0f }, { 0.00f, 0.00f, 0.00f, 1.0f }, 24.0f },
};


//  Источники света

// Два направленных источника. Позиции задаются в видовых координатах,
// поэтому установка выполняется после настройки камеры.
void setupLights()
{
    float amb0[4] = { 0.0f, 0.0f, 0.0f, 1.0f };
    float dif0[4] = { 0.85f, 0.82f, 0.75f, 1.0f };
    float spc0[4] = { 1.00f, 1.00f, 1.00f, 1.0f };
    float pos0[4] = { 0.45f, 0.65f, 1.00f, 0.0f }; // "ключевой" (сверху-слева)
    glEnable(GL_LIGHT0);
    glLightfv(GL_LIGHT0, GL_AMBIENT, amb0);
    glLightfv(GL_LIGHT0, GL_DIFFUSE, dif0);
    glLightfv(GL_LIGHT0, GL_SPECULAR, spc0);
    glLightfv(GL_LIGHT0, GL_POSITION, pos0);

    float dif1[4] = { 0.28f, 0.34f, 0.50f, 1.0f };
    float spc1[4] = { 0.30f, 0.36f, 0.55f, 1.0f };
    float pos1[4] = { -0.70f, -0.25f, 0.80f, 0.0f }; // холодный "заполняющий"
    glEnable(GL_LIGHT1);
    glLightfv(GL_LIGHT1, GL_AMBIENT, amb0);
    glLightfv(GL_LIGHT1, GL_DIFFUSE, dif1);
    glLightfv(GL_LIGHT1, GL_SPECULAR, spc1);
    glLightfv(GL_LIGHT1, GL_POSITION, pos1);
}


//  Спецэффекты: туман и отражение в полу

const float FLOOR_Y = -1.85f; // высота пола
const float FOG_COLOR[4] = { 0.055f, 0.070f, 0.105f, 1.0f };

void setupFog()
{
    if (!fogOn) { glDisable(GL_FOG); return; }
    glEnable(GL_FOG);
    glFogi(GL_FOG_MODE, GL_LINEAR);
    glFogfv(GL_FOG_COLOR, FOG_COLOR);
    glFogf(GL_FOG_START, 10.0f);  // до этого расстояния туман не виден
    glFogf(GL_FOG_END, 26.0f);    // здесь объект полностью "растворяется"
    glHint(GL_FOG_HINT, GL_NICEST);
}

// Пол: большая плоскость, уходящая в туман
void drawFloor()
{
    glDisable(GL_LIGHTING);
    glDisable(GL_TEXTURE_2D);
    glColor3f(0.16f, 0.20f, 0.28f);
    glBegin(GL_QUADS);
    glVertex3f(-60.0f, FLOOR_Y, -60.0f);
    glVertex3f(60.0f, FLOOR_Y, -60.0f);
    glVertex3f(60.0f, FLOOR_Y, 60.0f);
    glVertex3f(-60.0f, FLOOR_Y, 60.0f);
    glEnd();
    glEnable(GL_TEXTURE_2D);
    glEnable(GL_LIGHTING);
}


//  Отрисовка композиции из трёх букв ФИО

// Настройка материала и текстуры для буквы i
void setupLetter(int i)
{
    if (texturesOn) {
        glEnable(GL_TEXTURE_2D);
        glBindTexture(GL_TEXTURE_2D, g_tex[i].id); // у каждой буквы своя текстура
        g_texScale = g_tex[i].scale;
        applyMaterial(MAT_TEX);
    } else {
        glDisable(GL_TEXTURE_2D);
        applyMaterial(MAT_PLAIN[i]);
    }
}

// Буквы К, Д, А в ряд. alpha < 1 - полупрозрачная отрисовка (для отражения).
void drawLetters(float alpha)
{
    const float letterX[3] = { -3.0f, 0.0f, 3.0f };

    for (int i = 0; i < 3; ++i) {
        Material mat = texturesOn ? MAT_TEX : MAT_PLAIN[i];
        if (alpha < 1.0f) { // прозрачность задаётся через alpha материала
            mat.diffuse[3] = alpha;
            mat.specular[3] = alpha;
            mat.ambient[3] = alpha;
        }

        glPushMatrix();
        glTranslatef(letterX[i], 0.0f, 0.0f);
        setupLetter(i);
        applyMaterial(mat);
        if (i == 0) drawK();
        if (i == 1) drawD();
        if (i == 2) drawA();
        glPopMatrix();
    }
}

// Отражение: композиция зеркально отображается относительно плоскости пола.
// Рисуется с включённым смешиванием и без теста глубины, поэтому ложится
// полупрозрачным слоем поверх пола.
void drawReflection(const float orient[16])
{
    glDisable(GL_DEPTH_TEST);
    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);

    glPushMatrix();
    glTranslatef(0.0f, 2.0f * FLOOR_Y, 0.0f); // зеркало относительно пола
    glScalef(1.0f, -1.0f, 1.0f);              // собственно отражение
    glMultMatrixf(orient);
    drawLetters(0.32f);
    glPopMatrix();

    glDisable(GL_BLEND);
    glEnable(GL_DEPTH_TEST);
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
    c2[0] = c0[1] * c1[2] - c0[2] * c1[1]; // c2 = c0 x c1
    c2[1] = c0[2] * c1[0] - c0[0] * c1[2];
    c2[2] = c0[0] * c1[1] - c0[1] * c1[0];
}

void rotateOrientation(float angleDeg)
{
    glMatrixMode(GL_MODELVIEW);
    glPushMatrix();
    glLoadIdentity();
    // Ось - сумма включённых координатных осей (glRotatef сам её нормирует),
    // поэтому поворот возможен в произвольном направлении
    float ax = axisX ? 1.0f : 0.0f;
    float ay = axisY ? 1.0f : 0.0f;
    float az = axisZ ? 1.0f : 0.0f;
    glRotatef(angleDeg, ax, ay, az);
    glMultMatrixf(orient); // новый поворот * прежняя ориентация
    glGetFloatv(GL_MODELVIEW_MATRIX, orient);
    glPopMatrix();
    orthonormalize();
}


//  main

int main()
{
    if (!glfwInit()) return -1;

    glfwWindowHint(GLFW_SAMPLES, 4); // сглаживание краёв
    GLFWwindow* window = glfwCreateWindow(1100, 760, "Lab 3", NULL, NULL);
    if (window == NULL) {
        glfwTerminate();
        return -1;
    }
    glfwMakeContextCurrent(window);
    glfwSwapInterval(1); // вертикальная синхронизация

    if (!gladLoadGLLoader((GLADloadproc)glfwGetProcAddress)) return -1;

    glfwSetKeyCallback(window, key_callback);

    //  Одноразовая настройка состояния OpenGL
    glEnable(GL_DEPTH_TEST);   // для объёмных изображений нужен буфер глубины
    glEnable(GL_MULTISAMPLE);  // сглаживание
    glEnable(GL_TEXTURE_2D);
    glEnable(GL_LIGHTING);
    glEnable(GL_NORMALIZE);    // нормали единичны при любых преобразованиях
    glShadeModel(GL_SMOOTH);
    glLightModeli(GL_LIGHT_MODEL_LOCAL_VIEWER, GL_TRUE); // более точные блики
    float globalAmbient[4] = { 0.26f, 0.27f, 0.30f, 1.0f };
    glLightModelfv(GL_LIGHT_MODEL_AMBIENT, globalAmbient);

    setupTextures();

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
            std::string t = "Lab 3 | rotation: ";
            t += isRotating ? "ON" : "OFF";
            t += " | speed: " + std::to_string((int)rotSpeed) + " deg/s";
            t += rotDir > 0 ? " | dir: CCW" : " | dir: CW";
            t += " | axis: ";
            if (axisX) t += "X";
            if (axisY) t += "Y";
            if (axisZ) t += "Z";
            t += texturesOn ? " | textures: ON" : " | textures: OFF";
            t += fogOn ? " | fog: ON" : " | fog: OFF";
            t += mirrorOn ? " | reflection: ON" : " | reflection: OFF";
            glfwSetWindowTitle(window, t.c_str());
        }

        //  Отрисовка
        int fbw, fbh;
        glfwGetFramebufferSize(window, &fbw, &fbh);
        if (fbh == 0) fbh = 1;
        glViewport(0, 0, fbw, fbh);

        glClearColor(FOG_COLOR[0], FOG_COLOR[1], FOG_COLOR[2], 1.0f);
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);

        // Перспективная проекция
        glMatrixMode(GL_PROJECTION);
        glLoadIdentity();
        double nearZ = 1.0, farZ = 140.0;
        double top = nearZ * std::tan(45.0 * 0.5 * PI / 180.0);
        double right = top * (double)fbw / (double)fbh;
        glFrustum(-right, right, -top, top, nearZ, farZ);

        // Камера: отодвигаем сцену, чуть приподнимаемся и смотрим немного сверху
        glMatrixMode(GL_MODELVIEW);
        glLoadIdentity();
        glTranslatef(0.0f, 1.0f, -11.5f);
        glRotatef(10.0f, 1.0f, 0.0f, 0.0f);

        // Источники света и туман задаются до поворота композиции:
        // они привязаны к миру, а не к буквам
        setupLights();
        setupFog();

        drawFloor();
        if (mirrorOn) drawReflection(orient);

        // Поворот всей композиции
        glMultMatrixf(orient);
        drawLetters(1.0f);

        glfwSwapBuffers(window);
        glfwPollEvents();
    }

    glfwTerminate();
    return 0;
}
