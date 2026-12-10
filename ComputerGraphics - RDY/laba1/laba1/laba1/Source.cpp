#include <glad/glad.h>
#include <GLFW/glfw3.h>
#include <iostream>

// Глобальные флаги для управления вращением и перемещением
bool isRotating = false; // По умолчанию вращение выключено
bool isMoving = false;   // По умолчанию перемещение выключено

// Функция, которая будет вызываться при каждом нажатии клавиши
void key_callback(GLFWwindow* window, int key, int scancode, int action, int mods)
{
    // Если нажали клавишу '1'
    if (key == GLFW_KEY_1 && action == GLFW_PRESS) {
        isRotating = !isRotating; // Переключаем состояние (вкл/выкл)
    }
    // Если нажали клавишу '2'
    if (key == GLFW_KEY_2 && action == GLFW_PRESS) {
        isMoving = !isMoving;
    }
}

void drawLine(float x1, float y1, float x2, float y2)
{
    glVertex2f(x1, y1);
    glVertex2f(x2, y2);
}

void drawK(float x, float y, float w, float h)
{
    float midY = y + h * 0.5f;
    glBegin(GL_LINES);
    drawLine(x, y, x, y + h);
    drawLine(x, midY, x + w, y + h);
    drawLine(x, midY, x + w, y);
    glEnd();
}

void drawD(float x, float y, float w, float h)
{
    float legH = h * 0.15f;
    float topW = w * 0.7f;
    float topMargin = (w - topW) * 0.5f;
    float bodyY = y + legH;

    glBegin(GL_LINES);
    drawLine(x + topMargin, y + h, x + w - topMargin, y + h);
    drawLine(x + topMargin, y + h, x, bodyY);
    drawLine(x + w - topMargin, y + h, x + w, bodyY);
    drawLine(x, bodyY, x + w, bodyY);
    drawLine(x, bodyY, x, y);
    drawLine(x + w, bodyY, x + w, y);
    glEnd();
}

void drawA(float x, float y, float w, float h)
{
    float apexX = x + w * 0.5f;
    float crossY = y + h * 0.4f;
    glBegin(GL_LINES);
    drawLine(x, y, apexX, y + h);
    drawLine(x + w, y, apexX, y + h);
    drawLine(x + w * 0.25f, crossY, x + w * 0.75f, crossY);
    glEnd();
}

int main()
{
    if (!glfwInit()) return -1;

    GLFWwindow* window = glfwCreateWindow(800, 600, "Main", NULL, NULL);
    if (window == NULL) {
        glfwTerminate();
        return -1;
    }
    glfwMakeContextCurrent(window);

    if (!gladLoadGLLoader((GLADloadproc)glfwGetProcAddress)) return -1;

	// Регистрируем функцию обратного вызова для обработки нажатий клавиш
    glfwSetKeyCallback(window, key_callback);

    // Позиция группы букв (левый нижний угол)
    float posX = 50.0f;
    float posY = 50.0f;

    // Скорость перемещения
    float velX = 2.5f;
    float velY = 1.8f;

    // Углы вращения
    float angleK = 0.0f;
    float angleD = 0.0f;
    float angleA = 0.0f;

    // Размеры
    float w = 120.0f, h = 200.0f;
    float gap = 40.0f;
    float totalWidth = (w * 3) + (gap * 2);

    while (!glfwWindowShouldClose(window))
    {
        if (isMoving)
        {
            posX += velX;
            posY += velY;

            if (posX <= 0.0f || posX + totalWidth >= 800.0f) velX = -velX;
            if (posY <= 0.0f || posY + h >= 600.0f) velY = -velY;
        }

        if (isRotating)
        {
            angleK += 1.5f;
            angleD -= 2.0f;
            angleA += 1.0f;
        }

        // Отрисовка
        glClearColor(0.08f, 0.09f, 0.12f, 1.0f);
        glClear(GL_COLOR_BUFFER_BIT);

        glViewport(0, 0, 800, 600);
        glMatrixMode(GL_PROJECTION);
        glLoadIdentity();
        glOrtho(0.0, 800.0, 0.0, 600.0, -1000.0, 1000.0);

        glMatrixMode(GL_MODELVIEW);
        glLoadIdentity();

        glColor3f(0.0f, 0.0f, 0.0f);
        glLineWidth(4.0f);

        // Отрисовка К
        glPushMatrix();
        float cxK = posX + w / 2;
        float cyK = posY + h / 2;
        glTranslatef(cxK, cyK, 0.0f);
        glRotatef(angleK, 0.0f, 1.0f, 0.0f);
        glTranslatef(-cxK, -cyK, 0.0f);
        drawK(posX, posY, w, h);
        glPopMatrix();

        // Отрисовка Д
        glPushMatrix();
        float currentX_D = posX + w + gap;
        float cxD = currentX_D + w / 2;
        float cyD = posY + h / 2;
        glTranslatef(cxD, cyD, 0.0f);
        glRotatef(angleD, 0.0f, 1.0f, 0.0f);
        glTranslatef(-cxD, -cyD, 0.0f);
        drawD(currentX_D, posY, w, h);
        glPopMatrix();

        // Отрисовка А
        glPushMatrix();
        float currentX_A = posX + (w + gap) * 2;
        float cxA = currentX_A + w / 2;
        float cyA = posY + h / 2;
        glTranslatef(cxA, cyA, 0.0f);
        glRotatef(angleA, 0.0f, 1.0f, 0.0f);
        glRotatef(angleA * 0.5f, 0.0f, 0.0f, 1.0f);
        glTranslatef(-cxA, -cyA, 0.0f);
        drawA(currentX_A, posY, w, h);
        glPopMatrix();

        glfwSwapBuffers(window);
        glfwPollEvents();
    }

    glfwTerminate();
    return 0;
}