from pathlib import Path


def replace(path, old, new):
    p = Path(path)
    text = p.read_text()
    assert text.count(old) == 1, (path, old)
    p.write_text(text.replace(old, new))


tpd = "drivers/input/touchscreen/mediatek/mtk_tpd.c"
goodix = "drivers/input/touchscreen/mediatek/GT928/gt9xx_driver.c"
lcm = "drivers/misc/mediatek/lcm/lcm_driver_common/lcm_driver_common.c"
gpio = "drivers/misc/mediatek/lcm/lcm_driver_common/yt5760b_mygpio.c"
header = "include/linux/yt5760b_touch.h"
kconfig = "drivers/misc/mediatek/Kconfig"

replace(kconfig, "config YT5760B_ARM64_BOOT_STAGES\n", """config YT5760B_BEZEL_WAKE
	bool "Wake the YT5760B display from the Goodix bezel Power key"
	depends on YT5760B_ACC_TOUCH && SUSPEND
	help
	  Keep the shared panel and touchscreen supply on with the display
	  blank while ACC is on, and arm the Goodix external interrupt as a
	  wake source. Restore the normal power-off behavior on ACC off.

config YT5760B_ARM64_BOOT_STAGES
""")
replace(header, "void yt5760b_touch_set_acc(bool on);\n", """void yt5760b_touch_set_acc(bool on);

#ifdef CONFIG_YT5760B_BEZEL_WAKE
bool yt5760b_touch_acc_on(void);
void yt5760b_touch_set_blank_wake(bool enable);
void yt5760b_panel_acc_off(void);
#endif
""")
replace(goodix, "static unsigned int acc_touch_irq;\n", """static unsigned int acc_touch_irq;
#ifdef CONFIG_YT5760B_BEZEL_WAKE
static bool yt5760b_blank_wake;
static bool yt5760b_irq_wake_armed;

bool yt5760b_touch_acc_on(void)
{
	return READ_ONCE(acc_touch_on);
}

static void yt5760b_update_irq_wake(void)
{
	bool enable = yt5760b_blank_wake && acc_touch_on;
	int ret;

	if (!acc_touch_irq || enable == yt5760b_irq_wake_armed)
		return;
	ret = irq_set_irq_wake(acc_touch_irq, enable);
	if (ret)
		pr_warn("YT5760B Goodix IRQ wake %d failed: %d\\n", enable, ret);
	else
		yt5760b_irq_wake_armed = enable;
}

void yt5760b_touch_set_blank_wake(bool enable)
{
	mutex_lock(&i2c_access);
	yt5760b_blank_wake = enable;
	yt5760b_update_irq_wake();
	mutex_unlock(&i2c_access);
}
#endif
""")
replace(goodix, "		acc_touch_on = on;\n", """		WRITE_ONCE(acc_touch_on, on);
#ifdef CONFIG_YT5760B_BEZEL_WAKE
		yt5760b_update_irq_wake();
#endif
""")
replace(goodix, "	if (!acc_touch_on)\n		disable_irq(acc_touch_irq);\n	mutex_unlock(&i2c_access);", """	if (!acc_touch_on)
		disable_irq(acc_touch_irq);
#ifdef CONFIG_YT5760B_BEZEL_WAKE
	yt5760b_update_irq_wake();
#endif
	mutex_unlock(&i2c_access);""")
replace(goodix, "	acc_touch_irq = 0;\n", """#ifdef CONFIG_YT5760B_BEZEL_WAKE
	yt5760b_blank_wake = false;
	yt5760b_update_irq_wake();
	yt5760b_irq_wake_armed = false;
#endif
	acc_touch_irq = 0;
""")
replace(goodix, "{1080, 107, 583}", "{1080, 107, KEY_ASSISTANT}")
replace(goodix, """				key = yt_bezel_index(input_x, input_y);
				if (key >= 0) {""", """				key = yt_bezel_index(input_x, input_y);
#ifdef CONFIG_YT5760B_BEZEL_WAKE
				/* Ignore the main panel and other bezel keys while blank. */
				if (yt5760b_blank_wake &&
				    (key < 0 || yt_bezel_keys[key].code != KEY_ASSISTANT))
					continue;
#endif
				if (key >= 0) {""")
replace(tpd, "#include <linux/moduleparam.h>\n", "#include <linux/moduleparam.h>\n#include <linux/yt5760b_touch.h>\n")
replace(tpd, "static bool sleep_on_blank = !IS_ENABLED(CONFIG_JANCAR_SOLUTION);", """static bool sleep_on_blank = !IS_ENABLED(CONFIG_JANCAR_SOLUTION) &&
			     !IS_ENABLED(CONFIG_YT5760B_BEZEL_WAKE);""")
replace(tpd, "	return !sleep_on_blank;", """#ifdef CONFIG_YT5760B_BEZEL_WAKE
	if (!yt5760b_touch_acc_on())
		return false;
#endif
	return !READ_ONCE(sleep_on_blank);""")
replace(tpd, "		TPD_DMESG(\"LCD ON Notify\\n\");\n", """		TPD_DMESG("LCD ON Notify\\n");
#ifdef CONFIG_YT5760B_BEZEL_WAKE
		yt5760b_touch_set_blank_wake(false);
#endif
""")
replace(tpd, "		if (!sleep_on_blank && !tpd_suspend_flag) {", "		if (tpd_keeps_awake_on_blank() && !tpd_suspend_flag) {")
replace(tpd, "			tpd_kept_awake = 1;\n", """			tpd_kept_awake = 1;
#ifdef CONFIG_YT5760B_BEZEL_WAKE
			yt5760b_touch_set_blank_wake(true);
#endif
""")
replace(lcm, "#include <linux/suspend.h>\n", "#include <linux/suspend.h>\n#include <linux/mutex.h>\n#include <linux/yt5760b_touch.h>\n")
replace(lcm, "static void yt5760b_release_backlight(struct work_struct *work)\n", """#ifdef CONFIG_YT5760B_BEZEL_WAKE
static DEFINE_MUTEX(yt5760b_panel_rail_lock);
static bool yt5760b_panel_rail_held;

void yt5760b_panel_acc_off(void)
{
	mutex_lock(&yt5760b_panel_rail_lock);
	if (yt5760b_panel_rail_held) {
		lcm_gpio_output(LCM_POWER_EN_PIN, 0);
		yt5760b_panel_rail_held = false;
	}
	mutex_unlock(&yt5760b_panel_rail_lock);
}
#endif

static void lcm_cut_panel_supply_on_blank(void)
{
#ifdef CONFIG_YT5760B_BEZEL_WAKE
	mutex_lock(&yt5760b_panel_rail_lock);
	yt5760b_panel_rail_held = yt5760b_lvds_profile() && tpd_keeps_awake_on_blank();
	if (!yt5760b_panel_rail_held)
		lcm_gpio_output(LCM_POWER_EN_PIN, 0);
	mutex_unlock(&yt5760b_panel_rail_lock);
#else
	lcm_gpio_output(LCM_POWER_EN_PIN, 0);
#endif
}

static void yt5760b_release_backlight(struct work_struct *work)
""")
replace(lcm, "			/* jac_lcd_power_off_work powers the panel off */\n			lcm_gpio_output(LCM_POWER_EN_PIN, 0);", "			/* jac_lcd_power_off_work powers the panel off */\n			lcm_cut_panel_supply_on_blank();")
replace(lcm, "		lcm_gpio_output(LCM_POWER_EN_PIN, 0);\n		MDELAY(10);", "		lcm_cut_panel_supply_on_blank();\n		MDELAY(10);")
replace(lcm, "	if (yt5760b_lvds_profile()) {\n		lcm_valid_data_start_early();", """	if (yt5760b_lvds_profile()) {
#ifdef CONFIG_YT5760B_BEZEL_WAKE
		mutex_lock(&yt5760b_panel_rail_lock);
		yt5760b_panel_rail_held = false;
		mutex_unlock(&yt5760b_panel_rail_lock);
#endif
		lcm_valid_data_start_early();""")
replace(gpio, "		dev_info(misc->this_device, \"ACC state on=%d\\n\", on);", """#ifdef CONFIG_YT5760B_BEZEL_WAKE
		if (!on)
			yt5760b_panel_acc_off();
#endif
		dev_info(misc->this_device, "ACC state on=%d\\n", on);""")
replace(gpio, "	if (!on)\n		yt5760b_touch_set_acc(false);", """	if (!on) {
		yt5760b_touch_set_acc(false);
#ifdef CONFIG_YT5760B_BEZEL_WAKE
		yt5760b_panel_acc_off();
#endif
	}""")

with Path("arch/arm64/configs/yt5760b_ddk111.fragment").open("a") as out:
    out.write("\nCONFIG_YT5760B_BEZEL_WAKE=y\n")
