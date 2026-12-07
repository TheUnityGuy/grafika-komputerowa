#!/usr/bin/env python3
import math
import os
import sys

from glfw.GLFW import *

from OpenGL.GL import *
from OpenGL.GLU import *

from PIL import Image


viewer = [0.0, 0.0, 10.0]

theta = 0.0
pix2angle = 1.0

left_mouse_button_pressed = 0
mouse_x_pos_old = 0
delta_x = 0

mat_ambient = [1.0, 1.0, 1.0, 1.0]
mat_diffuse = [1.0, 1.0, 1.0, 1.0]
mat_specular = [1.0, 1.0, 1.0, 1.0]
mat_shininess = 20.0

light_ambient = [0.1, 0.1, 0.0, 1.0]
light_diffuse = [0.8, 0.8, 0.0, 1.0]
light_specular = [1.0, 1.0, 1.0, 1.0]
light_position = [0.0, 0.0, 10.0, 1.0]

att_constant = 1.0
att_linear = 0.05
att_quadratic = 0.001

#zadanie na 3.5: stan ukrywania jednej ze ścian ostrosłupa
hide_pyramid_wall = False

#zadanie na 4.0 i 4.5: lista wczytanych tekstur w pamięci RAM oraz indeks aktywnej tekstury
loaded_textures = []
current_texture_idx = 0

#zadanie na 5.0: siatka wierzchołków, normalnych i współrzędnych UV jajka
EGG_N = 21
egg_vertices = []
egg_normals = []
egg_uvs = []

active_shape = "triangle"


def load_image(filename):
    filepath = os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)
    return Image.open(filepath)


def upload_texture(image):
    glTexImage2D(
        GL_TEXTURE_2D, 0, 3, image.size[0], image.size[1], 0,
        GL_RGB, GL_UNSIGNED_BYTE, image.tobytes("raw", "RGB", 0, -1)
    )


#baza: trójkąt z kodu początkowego
def draw_base_triangle():
    glBegin(GL_TRIANGLES)
    glNormal3f(0.0, 0.0, 1.0)
    glTexCoord2f(0.0, 0.0)
    glVertex3f(-5.0, -5.0, 0.0)
    glTexCoord2f(1.0, 0.0)
    glVertex3f(5.0, -5.0, 0.0)
    glTexCoord2f(0.5, 1.0)
    glVertex3f(0.0, 5.0, 0.0)
    glEnd()


#zadanie na 3.0: oteksturowany kwadrat widoczny tylko z jednej strony (face culling)
def draw_textured_square():
    glBegin(GL_TRIANGLES)
    glNormal3f(0.0, 0.0, 1.0)

    glTexCoord2f(0.0, 0.0)
    glVertex3f(-3.0, -3.0, 0.0)
    glTexCoord2f(1.0, 0.0)
    glVertex3f(3.0, -3.0, 0.0)
    glTexCoord2f(1.0, 1.0)
    glVertex3f(3.0, 3.0, 0.0)

    glTexCoord2f(0.0, 0.0)
    glVertex3f(-3.0, -3.0, 0.0)
    glTexCoord2f(1.0, 1.0)
    glVertex3f(3.0, 3.0, 0.0)
    glTexCoord2f(0.0, 1.0)
    glVertex3f(-3.0, 3.0, 0.0)
    glEnd()


#zadanie na 3.5: oteksturowany ostrosłup z możliwością ukrycia jednej ze ścian
def draw_textured_pyramid():
    apex = (0.0, 0.0, 4.0)
    bl = (-3.0, -3.0, 0.0)
    br = (3.0, -3.0, 0.0)
    tr = (3.0, 3.0, 0.0)
    tl = (-3.0, 3.0, 0.0)

    glBegin(GL_TRIANGLES)

    #podstawa ostrosłupa (widoczna od strony -Z)
    glNormal3f(0.0, 0.0, -1.0)
    glTexCoord2f(0.0, 0.0)
    glVertex3f(*bl)
    glTexCoord2f(0.0, 1.0)
    glVertex3f(*tl)
    glTexCoord2f(1.0, 1.0)
    glVertex3f(*tr)

    glTexCoord2f(0.0, 0.0)
    glVertex3f(*bl)
    glTexCoord2f(1.0, 1.0)
    glVertex3f(*tr)
    glTexCoord2f(1.0, 0.0)
    glVertex3f(*br)

    #cztery ściany boczne (przy patrzeniu od strony wierzchołka tworzą pełny obraz)
    #ściana dolna (ukrywana/pokazywana h)
    if not hide_pyramid_wall:
        glNormal3f(0.0, -0.8, 0.6)
        glTexCoord2f(0.0, 0.0)
        glVertex3f(*bl)
        glTexCoord2f(1.0, 0.0)
        glVertex3f(*br)
        glTexCoord2f(0.5, 0.5)
        glVertex3f(*apex)

    #ściana prawa
    glNormal3f(0.8, 0.0, 0.6)
    glTexCoord2f(1.0, 0.0)
    glVertex3f(*br)
    glTexCoord2f(1.0, 1.0)
    glVertex3f(*tr)
    glTexCoord2f(0.5, 0.5)
    glVertex3f(*apex)

    #ściana górna
    glNormal3f(0.0, 0.8, 0.6)
    glTexCoord2f(1.0, 1.0)
    glVertex3f(*tr)
    glTexCoord2f(0.0, 1.0)
    glVertex3f(*tl)
    glTexCoord2f(0.5, 0.5)
    glVertex3f(*apex)

    #ściana lewa
    glNormal3f(-0.8, 0.0, 0.6)
    glTexCoord2f(0.0, 1.0)
    glVertex3f(*tl)
    glTexCoord2f(0.0, 0.0)
    glVertex3f(*bl)
    glTexCoord2f(0.5, 0.5)
    glVertex3f(*apex)

    glEnd()


#zadanie na 4.0: użycie wlasnej tekstury
def load_custom_texture():
    img = load_image("wlasna_tekstura.tga")
    loaded_textures.clear()
    loaded_textures.append(img)
    upload_texture(img)


#zadanie na 4.5: wczytanie wielu tekstur do RAM i przełączanie t
def init_multiple_textures():
    global current_texture_idx
    loaded_textures.clear()
    loaded_textures.append(load_image("tekstura.tga"))
    loaded_textures.append(load_image("wlasna_tekstura.tga"))
    current_texture_idx = 0
    upload_texture(loaded_textures[current_texture_idx])


def switch_texture():
    global current_texture_idx
    if len(loaded_textures) > 1:
        current_texture_idx = (current_texture_idx + 1) % len(loaded_textures)
        upload_texture(loaded_textures[current_texture_idx])
        print(f"aktywna tekstura: {current_texture_idx + 1}/{len(loaded_textures)}")


#zadanie na 5.0: nałożenie tekstury na jajko z zachowaniem face cullingu
def build_textured_egg(n):
    vertices = [[None] * n for _ in range(n)]
    normals = [[None] * n for _ in range(n)]
    uvs = [[None] * n for _ in range(n)]

    for i in range(n):
        u = i / (n - 1)
        for j in range(n):
            v = j / (n - 1)

            poly_u = -90 * u**5 + 225 * u**4 - 270 * u**3 + 180 * u**2 - 45 * u
            x = poly_u * math.cos(math.pi * v)
            y = 160 * u**4 - 320 * u**3 + 160 * u**2 - 5
            z = poly_u * math.sin(math.pi * v)
            vertices[i][j] = (x, y, z)

            d_poly_u = -450 * u**4 + 900 * u**3 - 810 * u**2 + 360 * u - 45
            neg_poly_u = 90 * u**5 - 225 * u**4 + 270 * u**3 - 180 * u**2 + 45 * u

            xu = d_poly_u * math.cos(math.pi * v)
            xv = math.pi * neg_poly_u * math.sin(math.pi * v)
            yu = 640 * u**3 - 960 * u**2 + 320 * u
            yv = 0.0
            zu = d_poly_u * math.sin(math.pi * v)
            zv = -math.pi * neg_poly_u * math.cos(math.pi * v)

            nx = yu * zv - zu * yv
            ny = zu * xv - xu * zv
            nz = xu * yv - yu * xv

            length = math.sqrt(nx * nx + ny * ny + nz * nz)
            if length < 1e-6:
                nx, ny, nz = (0.0, 1.0, 0.0) if abs(u - 0.5) < 1e-6 else (0.0, -1.0, 0.0)
            else:
                nx /= length
                ny /= length
                nz /= length
                if u > 0.5:
                    nx, ny, nz = -nx, -ny, -nz

            normals[i][j] = (nx, ny, nz)
            #mapowanie jednej całej tekstury na połówkę (u in [0, 0.5] oraz [0.5, 1])
            u_tex = 2.0 * u if u <= 0.5 else 2.0 * (1.0 - u)
            uvs[i][j] = (v, u_tex)

    return vertices, normals, uvs


def draw_textured_egg():
    glBegin(GL_TRIANGLES)
    for i in range(EGG_N - 1):
        u_mid = (i + 0.5) / (EGG_N - 1)
        for j in range(EGG_N - 1):
            p00, p10 = egg_vertices[i][j], egg_vertices[i + 1][j]
            p01, p11 = egg_vertices[i][j + 1], egg_vertices[i + 1][j + 1]
            n00, n10 = egg_normals[i][j], egg_normals[i + 1][j]
            n01, n11 = egg_normals[i][j + 1], egg_normals[i + 1][j + 1]
            t00, t10 = egg_uvs[i][j], egg_uvs[i + 1][j]
            t01, t11 = egg_uvs[i][j + 1], egg_uvs[i + 1][j + 1]

            #zachowanie kolejności CCW dla obu połówek przy aktywnym GL_CULL_FACE
            if u_mid <= 0.5:
                tri1 = ((p00, n00, t00), (p10, n10, t10), (p01, n01, t01))
                tri2 = ((p10, n10, t10), (p11, n11, t11), (p01, n01, t01))
            else:
                tri1 = ((p00, n00, t00), (p01, n01, t01), (p10, n10, t10))
                tri2 = ((p10, n10, t10), (p01, n01, t01), (p11, n11, t11))

            for p, n, t in tri1 + tri2:
                glNormal3f(*n)
                glTexCoord2f(*t)
                glVertex3f(*p)
    glEnd()


def startup():
    global active_shape, egg_vertices, egg_normals, egg_uvs

    update_viewport(None, 400, 400)
    glClearColor(0.0, 0.0, 0.0, 1.0)
    glEnable(GL_DEPTH_TEST)

    glMaterialfv(GL_FRONT, GL_AMBIENT, mat_ambient)
    glMaterialfv(GL_FRONT, GL_DIFFUSE, mat_diffuse)
    glMaterialfv(GL_FRONT, GL_SPECULAR, mat_specular)
    glMaterialf(GL_FRONT, GL_SHININESS, mat_shininess)

    glLightfv(GL_LIGHT0, GL_AMBIENT, light_ambient)
    glLightfv(GL_LIGHT0, GL_DIFFUSE, light_diffuse)
    glLightfv(GL_LIGHT0, GL_SPECULAR, light_specular)
    glLightfv(GL_LIGHT0, GL_POSITION, light_position)

    glLightf(GL_LIGHT0, GL_CONSTANT_ATTENUATION, att_constant)
    glLightf(GL_LIGHT0, GL_LINEAR_ATTENUATION, att_linear)
    glLightf(GL_LIGHT0, GL_QUADRATIC_ATTENUATION, att_quadratic)

    glShadeModel(GL_SMOOTH)
    glEnable(GL_LIGHTING)
    glEnable(GL_LIGHT0)

    glEnable(GL_TEXTURE_2D)
    glEnable(GL_CULL_FACE)
    glTexEnvi(GL_TEXTURE_ENV, GL_TEXTURE_ENV_MODE, GL_MODULATE)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)

    #baza: domyślna tekstura
    upload_texture(load_image("tekstura.tga"))

    #zadanie na 3.0: oteksturowany kwadrat
    active_shape = "square"

    #zadanie na 3.5: oteksturowany ostrosłup (h ukrywa ścianę)
    # active_shape = "pyramid"

    #zadanie na 4.0: wlasna tekstura
    # load_custom_texture()

    #zadanie na 4.5: dwie tekstury, przelaczanie - t
    # init_multiple_textures()

    #zadanie na 5.0: oteksturowane jajko z face cullingiem
    # egg_vertices, egg_normals, egg_uvs = build_textured_egg(EGG_N)
    # active_shape = "egg"


def shutdown():
    pass


def render(time):
    global theta, delta_x

    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glLoadIdentity()

    gluLookAt(viewer[0], viewer[1], viewer[2],
              0.0, 0.0, 0.0, 0.0, 1.0, 0.0)

    if left_mouse_button_pressed:
        theta += delta_x * pix2angle
    delta_x = 0

    glRotatef(theta, 0.0, 1.0, 0.0)

    if active_shape == "square":
        #zadanie na 3.0: rysowanie oteksturowanego kwadratu
        draw_textured_square()
    elif active_shape == "pyramid":
        #zadanie na 3.5: rysowanie oteksturowanego ostrosłupa
        draw_textured_pyramid()
    elif active_shape == "egg":
        #zadanie na 5.0: rysowanie oteksturowanego jajka
        draw_textured_egg()
    else:
        draw_base_triangle()

    glFlush()


def update_viewport(window, width, height):
    global pix2angle
    if width == 0:
        width = 1
    if height == 0:
        height = 1
    pix2angle = 360.0 / width

    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()

    gluPerspective(70, 1.0, 0.1, 300.0)

    if width <= height:
        glViewport(0, int((height - width) / 2), width, width)
    else:
        glViewport(int((width - height) / 2), 0, height, height)

    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()


def keyboard_key_callback(window, key, scancode, action, mods):
    global hide_pyramid_wall

    if action != GLFW_PRESS:
        return

    if key == GLFW_KEY_ESCAPE:
        glfwSetWindowShouldClose(window, GLFW_TRUE)

    #zadanie na 3.5
    elif key == GLFW_KEY_H:
        hide_pyramid_wall = not hide_pyramid_wall
        print(f"ściana ostrosłupa: {'ukryta' if hide_pyramid_wall else 'widoczna'}")

    #zadanie na 4.5
    elif key == GLFW_KEY_T:
        switch_texture()


def mouse_motion_callback(window, x_pos, y_pos):
    global delta_x
    global mouse_x_pos_old

    delta_x = x_pos - mouse_x_pos_old
    mouse_x_pos_old = x_pos


def mouse_button_callback(window, button, action, mods):
    global left_mouse_button_pressed

    if button == GLFW_MOUSE_BUTTON_LEFT and action == GLFW_PRESS:
        left_mouse_button_pressed = 1
    else:
        left_mouse_button_pressed = 0


def main():
    if not glfwInit():
        sys.exit(-1)

    window = glfwCreateWindow(400, 400, __file__, None, None)
    if not window:
        glfwTerminate()
        sys.exit(-1)

    glfwMakeContextCurrent(window)
    glfwSetFramebufferSizeCallback(window, update_viewport)
    glfwSetKeyCallback(window, keyboard_key_callback)
    glfwSetCursorPosCallback(window, mouse_motion_callback)
    glfwSetMouseButtonCallback(window, mouse_button_callback)
    glfwSwapInterval(1)

    startup()
    while not glfwWindowShouldClose(window):
        render(glfwGetTime())
        glfwSwapBuffers(window)
        glfwPollEvents()
    shutdown()

    glfwTerminate()


if __name__ == '__main__':
    main()
