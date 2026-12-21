// xbrz_cli: escala imagenes pequenas con xBRZ (pixel art) para el launcher de Power of Chaos HD.
// Uso: xbrz_cli <factor 2..6> <lista.txt>   (cada linea: entrada.raw<TAB>salida.raw)
// Formato .raw: "XBZ1", ancho (uint32), alto (uint32), luego ancho*alto pixeles RGBA (4 bytes).
// Este programa y xBRZ (xbrz.cpp/.h, Zenju) se distribuyen bajo GPL v3: ver License.txt.
#include "xbrz.cpp"   // una sola unidad: xbrz.h define xbrz_scale_defaults en el propio encabezado
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <string>
#include <cstdint>

static bool leer(const std::string& p, std::vector<uint32_t>& px, uint32_t& w, uint32_t& h) {
    FILE* f = std::fopen(p.c_str(), "rb"); if (!f) return false;
    char tag[4]; bool ok = std::fread(tag, 1, 4, f) == 4 && std::memcmp(tag, "XBZ1", 4) == 0
        && std::fread(&w, 4, 1, f) == 1 && std::fread(&h, 4, 1, f) == 1 && w > 0 && h > 0 && w < 20000 && h < 20000;
    if (ok) { px.resize(size_t(w) * h); ok = std::fread(px.data(), 4, px.size(), f) == px.size(); }
    std::fclose(f); return ok;
}

static bool escribir(const std::string& p, const std::vector<uint32_t>& px, uint32_t w, uint32_t h) {
    FILE* f = std::fopen(p.c_str(), "wb"); if (!f) return false;
    bool ok = std::fwrite("XBZ1", 1, 4, f) == 4 && std::fwrite(&w, 4, 1, f) == 1 && std::fwrite(&h, 4, 1, f) == 1
        && std::fwrite(px.data(), 4, px.size(), f) == px.size();
    std::fclose(f); return ok;
}

int main(int argc, char** argv) {
    if (argc != 3) { std::fprintf(stderr, "uso: xbrz_cli <factor> <lista.txt>\n"); return 2; }
    int factor = std::atoi(argv[1]);
    if (factor < 2 || factor > SCALE_FACTOR_MAX) { std::fprintf(stderr, "factor 2..6\n"); return 2; }
    FILE* l = std::fopen(argv[2], "rb"); if (!l) { std::fprintf(stderr, "no se pudo abrir la lista\n"); return 2; }
    char linea[8192]; int bien = 0, mal = 0;
    while (std::fgets(linea, sizeof linea, l)) {
        std::string s(linea); while (!s.empty() && (s.back() == '\n' || s.back() == '\r')) s.pop_back();
        size_t tab = s.find('\t'); if (tab == std::string::npos) continue;
        std::vector<uint32_t> src; uint32_t w = 0, h = 0;
        if (!leer(s.substr(0, tab), src, w, h)) { mal++; continue; }
        std::vector<uint32_t> dst(size_t(w) * h * factor * factor);
        xbrz_scale_defaults(size_t(factor), src.data(), dst.data(), int(w), int(h), ColorFormat::RGBA);
        if (escribir(s.substr(tab + 1), dst, w * factor, h * factor)) bien++; else mal++;
    }
    std::fclose(l);
    std::printf("xbrz: %d bien, %d mal\n", bien, mal);
    return mal ? 1 : 0;
}
