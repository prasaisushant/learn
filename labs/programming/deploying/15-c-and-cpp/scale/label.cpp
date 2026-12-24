// Prints a label, in C++.
#include <iostream>
#include <string>

int main() {
    std::string name = "Espresso Blue Cup";
    std::cout << "+" << std::string(name.size() + 2, '-') << "+\n| " << name << " |\n";
}
