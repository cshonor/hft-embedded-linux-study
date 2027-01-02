// item01-three-forms.cpp
// Item 1「理解模板类型推导」三种形态的全部示例调用。
// 每个 static_assert 在编译期验证一次推导结果：编译通过 = 推导与笔记所述一致。
//
// 编译运行（C++17）：
//   g++ -std=c++17 -Wall -Wextra item01-three-forms.cpp && ./a.out
//
// 验证手法：probe 系列只有声明没有定义——它们只出现在 decltype 里（不求值，
// 不会真调用），利用返回类型 As<T> 把推导出的 T "套"出来给 is_same_v 检查。

#include <cstdio>
#include <type_traits>
#include <utility>    // std::move

template<class T> struct As { using type = T; };

// ---------- 三种形态的 probe ----------
template<class T> As<T> probeRef(T&);        // 形态一：ParamType = T&
template<class T> As<T> probeCRef(const T&); // 形态一变体：ParamType = const T&
template<class T> As<T> probeUni(T&&);       // 形态二：ParamType = T&&（万能引用）
template<class T> As<T> probeVal(T);         // 形态三：ParamType = T（按值）

int main() {
    int x = 27;
    const int cx = x;
    const int& rx = x;                       // rx 是 x 的 const 引用
    const char* const ptr = "hello";         // 顶层 const（指针本身）+ 底层 const（字符）

    // ===== 形态一：T& =====
    // 规则：忽略实参引用性，const 保留进 T
    static_assert(std::is_same_v<decltype(probeRef(x)),  As<int>>);
    static_assert(std::is_same_v<decltype(probeRef(cx)), As<const int>>);  // const 没处去，进 T
    static_assert(std::is_same_v<decltype(probeRef(rx)), As<const int>>);  // 引用性被忽略

    // ===== 形态一变体：const T& =====
    // 外壳自己带 const，实参的 const 被外壳收走，不进 T
    static_assert(std::is_same_v<decltype(probeCRef(x)),  As<int>>);
    static_assert(std::is_same_v<decltype(probeCRef(cx)), As<int>>);       // T = int，不是 const int
    static_assert(std::is_same_v<decltype(probeCRef(27)), As<int>>);       // const T& 能绑右值

    // ===== 形态二：T&&（万能引用）=====
    // 左值实参 → T 推成左值引用；右值实参 → T 推成类型本身
    static_assert(std::is_same_v<decltype(probeUni(x)),  As<int&>>);        // 左值
    static_assert(std::is_same_v<decltype(probeUni(cx)), As<const int&>>);  // const 左值
    static_assert(std::is_same_v<decltype(probeUni(27)), As<int>>);         // 右值
    static_assert(std::is_same_v<decltype(probeUni(std::move(x))), As<int>>); // move 产出右值

    // ===== 形态三：按值 T =====
    // 规则：剥引用性 + 剥顶层 const，保留底层 const
    static_assert(std::is_same_v<decltype(probeVal(x)),   As<int>>);
    static_assert(std::is_same_v<decltype(probeVal(cx)),  As<int>>);         // 顶层 const 剥掉
    static_assert(std::is_same_v<decltype(probeVal(rx)),  As<int>>);         // 引用性、顶层 const 都剥
    static_assert(std::is_same_v<decltype(probeVal(ptr)), As<const char*>>); // 底层 const 保留

    std::puts("all static_assert passed: T deductions match Item 1 rules");
    return 0;
}
